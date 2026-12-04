from rest_framework import viewsets, permissions
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import (MoneyAccount, MoneyCategory, MoneyTransaction, FinancialContact, Debt, 
                     DebtPayment, FinancialGoal, PlannedPurchase, IncomeSource)
from .serializers import (
    MoneyAccountSerializer, MoneyCategorySerializer, MoneyTransactionSerializer, 
    FinancialContactSerializer, DebtSerializer, DebtPaymentSerializer, 
    FinancialGoalSerializer, PlannedPurchaseSerializer, IncomeSourceSerializer
)
from .services.cash_flow_service import CashFlowService
from .services.affordability_service import AffordabilityService
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
import datetime
from decimal import Decimal

# User-isolated ViewSet Base
class UserIsolatedViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)
        
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class MoneyAccountViewSet(UserIsolatedViewSet):
    queryset = MoneyAccount.objects.all()
    serializer_class = MoneyAccountSerializer

class MoneyCategoryViewSet(UserIsolatedViewSet):
    queryset = MoneyCategory.objects.all()
    serializer_class = MoneyCategorySerializer

class MoneyTransactionViewSet(UserIsolatedViewSet):
    queryset = MoneyTransaction.objects.all().order_by('-date')
    serializer_class = MoneyTransactionSerializer

    def perform_create(self, serializer):
        # Automatically assign the first account if none provided
        account = serializer.validated_data.get('account')
        if not account:
            account = self.request.user.money_accounts.first()
        serializer.save(user=self.request.user, account=account)

class FinancialContactViewSet(UserIsolatedViewSet):
    queryset = FinancialContact.objects.all()
    serializer_class = FinancialContactSerializer

class IncomeSourceViewSet(UserIsolatedViewSet):
    queryset = IncomeSource.objects.all()
    serializer_class = IncomeSourceSerializer

class DebtViewSet(UserIsolatedViewSet):
    queryset = Debt.objects.all().select_related('contact').prefetch_related('payments').order_by('-created_at')
    serializer_class = DebtSerializer

    def _resolve_contact(self, serializer):
        person_name = (serializer.validated_data.pop('person_name', '') or '').strip()
        if person_name:
            contact, _ = FinancialContact.objects.get_or_create(
                user=self.request.user,
                name=person_name
            )
            return contact
        return serializer.validated_data.get('contact')

    def perform_create(self, serializer):
        contact = self._resolve_contact(serializer)
        serializer.save(user=self.request.user, contact=contact)

    def perform_update(self, serializer):
        contact = self._resolve_contact(serializer)
        kwargs = {'contact': contact} if contact is not None else {}
        serializer.save(**kwargs)

    @action(detail=True, methods=['post'])
    def settle(self, request, pk=None):
        """Record a partial or full settlement/payment for a Hisaab (Lena/Dena) entry."""
        debt = self.get_object()
        try:
            amount = Decimal(str(request.data.get('amount') or '0'))
        except Exception:
            return Response({'error': 'Valid amount required.'}, status=400)

        if amount <= 0:
            return Response({'error': 'Amount must be greater than zero.'}, status=400)

        note = (request.data.get('note') or '').strip()
        pay_date_str = request.data.get('payment_date')
        try:
            pay_date = datetime.date.fromisoformat(pay_date_str) if pay_date_str else datetime.date.today()
        except Exception:
            pay_date = datetime.date.today()

        DebtPayment.objects.create(
            debt=debt,
            amount=amount,
            principal_allocated=amount,
            interest_allocated=Decimal('0.00'),
            payment_date=pay_date,
            notes=note or ('Received' if debt.debt_type == 'OWED_TO_ME' else 'Paid')
        )

        debt.outstanding_principal = max(Decimal('0.00'), debt.outstanding_principal - amount)
        if debt.outstanding_principal <= Decimal('0.00'):
            debt.outstanding_principal = Decimal('0.00')
            debt.is_closed = True
        debt.save()

        if request.data.get('add_to_wallet'):
            account = self.request.user.money_accounts.first()
            if not account:
                account = MoneyAccount.objects.create(user=self.request.user, name="Main Wallet", account_type="CASH")
            tx_type = 'INCOME' if debt.debt_type == 'OWED_TO_ME' else 'DEBT_PAYMENT'
            MoneyTransaction.objects.create(
                user=self.request.user,
                account=account,
                transaction_type=tx_type,
                amount=amount,
                date=datetime.datetime.combine(pay_date, datetime.time(12, 0)),
                description=note or f"{'Received from' if debt.debt_type == 'OWED_TO_ME' else 'Paid to'} {debt.contact.name if debt.contact else debt.name}"
            )

        return Response(DebtSerializer(debt).data)

    @action(detail=True, methods=['post'])
    def add_more(self, request, pk=None):
        """Increase an existing receivable or payable balance and log it in transaction history."""
        debt = self.get_object()
        try:
            amount = Decimal(str(request.data.get('amount') or '0'))
        except Exception:
            return Response({'error': 'Valid amount required.'}, status=400)

        if amount <= 0:
            return Response({'error': 'Amount must be greater than zero.'}, status=400)

        note = (request.data.get('note') or '').strip()
        pay_date_str = request.data.get('payment_date')
        try:
            pay_date = datetime.date.fromisoformat(pay_date_str) if pay_date_str else datetime.date.today()
        except Exception:
            pay_date = datetime.date.today()

        DebtPayment.objects.create(
            debt=debt,
            amount=amount,
            principal_allocated=-amount,
            interest_allocated=Decimal('0.00'),
            payment_date=pay_date,
            notes=note or ('Added to Receivable' if debt.debt_type == 'OWED_TO_ME' else 'Added to Payable')
        )

        debt.original_principal += amount
        debt.outstanding_principal += amount
        debt.is_closed = False
        debt.save()
        return Response(DebtSerializer(debt).data)

class DebtPaymentViewSet(viewsets.ModelViewSet):
    queryset = DebtPayment.objects.all()
    serializer_class = DebtPaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(debt__user=self.request.user)
        
    def perform_create(self, serializer):
        from decimal import Decimal
        from .services.interest_service import InterestService
        payment = serializer.save()
        debt = payment.debt
        
        # Simple allocation logic: Pay interest first, then principal.
        # Calculate pending interest (simplified for MVP: assume 30 days since last payment)
        pending_interest = InterestService.calculate_interest_for_debt(debt, days=30)
        
        if payment.amount >= pending_interest:
            payment.interest_allocated = pending_interest
            payment.principal_allocated = payment.amount - pending_interest
        else:
            payment.interest_allocated = payment.amount
            payment.principal_allocated = Decimal('0.00')
            
        payment.save()
        
        # Update Debt Outstanding
        debt.outstanding_principal -= payment.principal_allocated
        if debt.outstanding_principal <= 0:
            debt.is_closed = True
            debt.outstanding_principal = Decimal('0.00')
        debt.save()
        
        # Also create a unified MoneyTransaction for audibility
        from .models import MoneyTransaction
        # Find default account or create one
        account = self.request.user.money_accounts.first() 
        if account:
            MoneyTransaction.objects.create(
                user=self.request.user,
                account=account,
                debt_payment=payment,
                transaction_type='DEBT_PAYMENT',
                amount=payment.amount,
                date=payment.payment_date,
                description=f"Payment for {debt.name}"
            )

class FinancialGoalViewSet(UserIsolatedViewSet):
    queryset = FinancialGoal.objects.all()
    serializer_class = FinancialGoalSerializer

class PlannedPurchaseViewSet(UserIsolatedViewSet):
    queryset = PlannedPurchase.objects.all()
    serializer_class = PlannedPurchaseSerializer

    @action(detail=True, methods=['get'])
    def afford(self, request, pk=None):
        purchase = self.get_object()
        result = AffordabilityService.evaluate_purchase(request.user, purchase.price, purchase.target_date)
        return Response(result)

class DashboardAPIView(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        now = datetime.datetime.now()
        
        # Ensure user has a default account
        if not MoneyAccount.objects.filter(user=request.user).exists():
            MoneyAccount.objects.create(user=request.user, name="Main Wallet", account_type="CASH")
            
        net_worth_data = CashFlowService.get_net_worth(request.user)
        cash_flow_data = CashFlowService.get_monthly_cash_flow(request.user, now.year, now.month)
        
        # Fetch Receivables (OWED_TO_ME), Payables (I_OWE), Payment History & Income sources
        active_qs = Debt.objects.filter(user=request.user, is_closed=False).select_related('contact').prefetch_related('payments').order_by('-created_at')
        closed_qs = Debt.objects.filter(user=request.user, is_closed=True).select_related('contact').prefetch_related('payments').order_by('-updated_at')[:15]
        active_debts = DebtSerializer(active_qs, many=True).data
        closed_debts = DebtSerializer(closed_qs, many=True).data
        income_sources = IncomeSourceSerializer(IncomeSource.objects.filter(user=request.user, is_active=True), many=True).data

        recent_pay_qs = DebtPayment.objects.filter(debt__user=request.user).select_related('debt', 'debt__contact').order_by('-payment_date', '-created_at')[:40]
        recent_payments = [
            {
                'id': p.id,
                'debt_id': p.debt_id,
                'person_name': p.debt.contact.name if p.debt.contact else '',
                'debt_name': p.debt.name,
                'debt_type': p.debt.debt_type,
                'amount': float(p.amount),
                'kind': 'ADD_MORE' if p.principal_allocated < 0 else 'SETTLE',
                'payment_date': p.payment_date.isoformat(),
                'notes': p.notes,
                'remaining': float(p.debt.outstanding_principal),
            }
            for p in recent_pay_qs
        ]

        to_receive = sum((d.outstanding_principal for d in active_qs if d.debt_type == 'OWED_TO_ME'), Decimal('0.00'))
        to_pay = sum((d.outstanding_principal for d in active_qs if d.debt_type == 'I_OWE'), Decimal('0.00'))

        return Response({
            'net_worth': net_worth_data,
            'cash_flow': cash_flow_data,
            'debts': active_debts,
            'closed_debts': closed_debts,
            'recent_payments': recent_payments,
            'hisaab_summary': {
                'to_receive': float(to_receive),
                'to_pay': float(to_pay),
                'net_hisaab': float(to_receive - to_pay),
            },
            'income_sources': income_sources,
            'month': now.strftime("%B %Y")
        })

class StrategyAPIView(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def compare(self, request):
        from .services.strategy_service import StrategyService
        debts = list(Debt.objects.filter(user=request.user, is_closed=False, debt_type='I_OWE'))
        
        # We calculate an estimated monthly surplus
        now = datetime.datetime.now()
        cash_flow = CashFlowService.get_monthly_cash_flow(request.user, now.year, now.month)
        surplus = cash_flow['surplus'] if cash_flow['surplus'] > 0 else Decimal('1000.00') # fallback
        
        snowball = StrategyService.project_payoff(debts, 'SNOWBALL', surplus)
        avalanche = StrategyService.project_payoff(debts, 'AVALANCHE', surplus)
        cash_flow_strategy = StrategyService.project_payoff(debts, 'CASH_FLOW', surplus)
        
        return Response({
            'snowball': snowball,
            'avalanche': avalanche,
            'cash_flow': cash_flow_strategy
        })

class InsightsAPIView(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def recommendations(self, request):
        from .services.rule_engine_service import RuleEngineService
        from .services.ai_service import AIService
        
        rule_insights = RuleEngineService.analyze_financials(request.user)
        ai_insights = AIService.generate_recommendations(request.user)
        
        return Response({
            'rules': rule_insights,
            'ai': ai_insights
        })

# Main Frontend Entry Point
class MoneyDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'money_management/dashboard.html'


# --- Daily Compounding & Target Tracker Views ---
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_http_methods
import json
from .models import CompoundingPlan, CompoundingDayLog
from .services.compounding_service import generate_compounding_schedule, recalculate_plan_from_logs


class CompoundingTargetsView(LoginRequiredMixin, TemplateView):
    template_name = 'money_management/targets.html'


def _parse_plan_payload(data):
    """Extracts and validates calculator parameters from JSON body."""
    name = (data.get('name') or 'Daily Target Challenge').strip()[:255]
    principal = Decimal(str(data.get('principal_amount') or '10000'))
    rate_value = Decimal(str(data.get('rate_value') or '3.5'))
    rate_type = data.get('rate_type') or 'DAILY_PCT'
    if rate_type not in dict(CompoundingPlan.RATE_TYPE_CHOICES):
        rate_type = 'DAILY_PCT'

    years = max(0, int(data.get('years') or 0))
    months = max(0, int(data.get('months') or 0))
    days = max(0, int(data.get('days') or 0))
    if years == 0 and months == 0 and days == 0:
        days = 30

    include_all_days = bool(data.get('include_all_days', True))
    reinvest_rate = max(0, min(100, int(data.get('reinvest_rate', 100))))

    contribution_type = data.get('contribution_type') or 'NONE'
    if contribution_type not in dict(CompoundingPlan.CONTRIBUTION_TYPE_CHOICES):
        contribution_type = 'NONE'
    contribution_amount = Decimal(str(data.get('contribution_amount') or '0'))
    contribution_freq = data.get('contribution_freq') or 'DAILY'
    if contribution_freq not in dict(CompoundingPlan.CONTRIBUTION_FREQ_CHOICES):
        contribution_freq = 'DAILY'

    start_date_str = data.get('start_date')
    if start_date_str:
        start_date = datetime.date.fromisoformat(start_date_str)
    else:
        start_date = timezone.localdate()

    return {
        'name': name,
        'principal_amount': principal,
        'rate_value': rate_value,
        'rate_type': rate_type,
        'years': years,
        'months': months,
        'days': days,
        'include_all_days': include_all_days,
        'reinvest_rate': reinvest_rate,
        'contribution_type': contribution_type,
        'contribution_amount': contribution_amount,
        'contribution_freq': contribution_freq,
        'start_date': start_date,
    }


def _serialize_plan_detail(plan):
    logs = list(plan.day_logs.order_by('day_number'))
    today = timezone.localdate()

    achieved_logs = [l for l in logs if l.status == 'ACHIEVED']
    missed_logs = [l for l in logs if l.status == 'MISSED']
    achieved_count = len(achieved_logs)
    total_steps = len(logs) or plan.total_steps

    # Calculate consecutive achieved streak from day 1 or trailing achieved sequence
    current_streak = 0
    for l in logs:
        if l.status == 'ACHIEVED':
            current_streak += 1
        elif l.status == 'MISSED':
            current_streak = 0
        else:
            break

    # Current live balance = closing of last non-pending log, else principal
    non_pending = [l for l in logs if l.status in ('ACHIEVED', 'MISSED')]
    current_balance = non_pending[-1].expected_closing_balance if non_pending else plan.principal_amount

    # Actual profit earned & withdrawn so far
    actual_earned = Decimal('0.00')
    actual_withdrawn = Decimal('0.00')
    reinvest_frac = Decimal(int(plan.reinvest_rate)) / Decimal('100')
    for l in non_pending:
        p = l.actual_profit if l.actual_profit is not None else (l.target_profit if l.status == 'ACHIEVED' else Decimal('0.00'))
        actual_earned += p
        if l.status == 'ACHIEVED':
            actual_withdrawn += (p - (p * reinvest_frac)).quantize(Decimal('0.01'))

    next_pending = next((l for l in logs if l.status == 'PENDING'), None)
    today_log = next((l for l in logs if l.date == today), None) or next_pending

    days_data = []
    for l in logs:
        days_data.append({
            'id': l.id,
            'day_number': l.day_number,
            'date': l.date.isoformat(),
            'date_display': l.date.strftime('%d %b %Y'),
            'weekday': l.date.strftime('%a'),
            'is_today': (l.date == today),
            'opening_balance': float(l.opening_balance),
            'target_profit': float(l.target_profit),
            'reinvested_profit': float(l.reinvested_profit),
            'withdrawn_profit': float(l.withdrawn_profit),
            'contribution': float(l.contribution),
            'expected_closing_balance': float(l.expected_closing_balance),
            'status': l.status,
            'actual_profit': float(l.actual_profit) if l.actual_profit is not None else None,
            'note': l.note,
        })

    return {
        'plan': {
            'id': plan.id,
            'name': plan.name,
            'principal_amount': float(plan.principal_amount),
            'rate_value': float(plan.rate_value),
            'rate_type': plan.rate_type,
            'rate_type_label': plan.get_rate_type_display(),
            'years': plan.years,
            'months': plan.months,
            'days': plan.days,
            'include_all_days': plan.include_all_days,
            'reinvest_rate': plan.reinvest_rate,
            'contribution_type': plan.contribution_type,
            'contribution_amount': float(plan.contribution_amount),
            'contribution_freq': plan.contribution_freq,
            'start_date': plan.start_date.isoformat(),
            'projected_final_balance': float(plan.projected_final_balance),
            'projected_total_profit': float(plan.projected_total_profit),
            'projected_withdrawn_profit': float(plan.projected_withdrawn_profit),
            'total_steps': total_steps,
        },
        'stats': {
            'achieved_count': achieved_count,
            'missed_count': len(missed_logs),
            'pending_count': total_steps - achieved_count - len(missed_logs),
            'total_steps': total_steps,
            'progress_pct': round((achieved_count / total_steps * 100), 1) if total_steps else 0,
            'current_streak': current_streak,
            'current_balance': float(current_balance),
            'actual_earned': float(actual_earned),
            'actual_withdrawn': float(actual_withdrawn),
            'today_target_profit': float(today_log.target_profit) if today_log else 0.0,
            'today_day_number': today_log.day_number if today_log else None,
            'today_date_display': today_log.date.strftime('%d %b %Y') if today_log else None,
            'today_status': today_log.status if today_log else None,
        },
        'days': days_data,
    }


@login_required
@require_http_methods(["POST"])
def api_compounding_preview(request):
    try:
        body = json.loads(request.body.decode('utf-8'))
        params = _parse_plan_payload(body)
        if params['principal_amount'] <= 0:
            return JsonResponse({'error': 'Principal amount must be positive.'}, status=400)
        sched = generate_compounding_schedule(**params)
        preview_rows = [
            {
                'day_number': r['day_number'],
                'date': r['date'].isoformat(),
                'date_display': r['date'].strftime('%d %b %Y'),
                'weekday': r['date'].strftime('%a'),
                'opening_balance': float(r['opening_balance']),
                'target_profit': float(r['target_profit']),
                'reinvested_profit': float(r['reinvested_profit']),
                'withdrawn_profit': float(r['withdrawn_profit']),
                'contribution': float(r['contribution']),
                'expected_closing_balance': float(r['expected_closing_balance']),
            }
            for r in sched['rows']
        ]
        return JsonResponse({
            'summary': {
                'principal_amount': float(params['principal_amount']),
                'total_steps': sched['total_steps'],
                'end_date_display': sched['end_date'].strftime('%d %b %Y'),
                'projected_final_balance': float(sched['projected_final_balance']),
                'projected_total_profit': float(sched['projected_total_profit']),
                'projected_withdrawn_profit': float(sched['projected_withdrawn_profit']),
                'total_contributions': float(sched['total_contributions']),
                'roi_pct': round(float((sched['projected_total_profit'] / params['principal_amount']) * 100), 1),
            },
            'rows': preview_rows,
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@require_http_methods(["GET", "POST"])
def api_compounding_plans(request):
    if request.method == 'GET':
        plans = CompoundingPlan.objects.filter(user=request.user).order_by('-created_at')
        result = []
        for p in plans:
            total = p.day_logs.count()
            done = p.day_logs.filter(status='ACHIEVED').count()
            result.append({
                'id': p.id,
                'name': p.name,
                'principal_amount': float(p.principal_amount),
                'rate_value': float(p.rate_value),
                'rate_type_label': p.get_rate_type_display(),
                'total_steps': total,
                'achieved_count': done,
                'progress_pct': round((done / total * 100), 1) if total else 0,
                'projected_final_balance': float(p.projected_final_balance),
                'start_date': p.start_date.strftime('%d %b %Y'),
            })
        return JsonResponse({'plans': result})

    try:
        body = json.loads(request.body.decode('utf-8'))
        params = _parse_plan_payload(body)
        sched = generate_compounding_schedule(**params)
        if not sched['rows']:
            return JsonResponse({'error': 'Duration must include at least 1 active day.'}, status=400)

        plan = CompoundingPlan.objects.create(
            user=request.user,
            name=params['name'],
            principal_amount=params['principal_amount'],
            rate_value=params['rate_value'],
            rate_type=params['rate_type'],
            years=params['years'],
            months=params['months'],
            days=params['days'],
            include_all_days=params['include_all_days'],
            reinvest_rate=params['reinvest_rate'],
            contribution_type=params['contribution_type'],
            contribution_amount=params['contribution_amount'],
            contribution_freq=params['contribution_freq'],
            start_date=params['start_date'],
            projected_final_balance=sched['projected_final_balance'],
            projected_total_profit=sched['projected_total_profit'],
            projected_withdrawn_profit=sched['projected_withdrawn_profit'],
            total_steps=sched['total_steps'],
        )

        day_objs = [
            CompoundingDayLog(
                plan=plan,
                day_number=r['day_number'],
                date=r['date'],
                opening_balance=r['opening_balance'],
                target_profit=r['target_profit'],
                reinvested_profit=r['reinvested_profit'],
                withdrawn_profit=r['withdrawn_profit'],
                contribution=r['contribution'],
                expected_closing_balance=r['expected_closing_balance'],
            )
            for r in sched['rows']
        ]
        CompoundingDayLog.objects.bulk_create(day_objs)
        return JsonResponse(_serialize_plan_detail(plan), status=201)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@require_http_methods(["GET", "DELETE"])
def api_compounding_plan_detail(request, plan_id):
    plan = get_object_or_404(CompoundingPlan, id=plan_id, user=request.user)
    if request.method == 'DELETE':
        plan.delete()
        return JsonResponse({'deleted': True})
    return JsonResponse(_serialize_plan_detail(plan))


@login_required
@require_http_methods(["POST"])
def api_compounding_day_toggle(request, day_id):
    day_log = get_object_or_404(CompoundingDayLog, id=day_id, plan__user=request.user)
    plan = day_log.plan
    try:
        body = json.loads(request.body.decode('utf-8')) if request.body else {}
    except Exception:
        body = {}

    new_status = body.get('status')
    if new_status not in ('PENDING', 'ACHIEVED', 'MISSED'):
        # Toggle PENDING <-> ACHIEVED
        new_status = 'PENDING' if day_log.status == 'ACHIEVED' else 'ACHIEVED'

    day_log.status = new_status
    if 'actual_profit' in body:
        val = body.get('actual_profit')
        day_log.actual_profit = Decimal(str(val)) if val not in (None, '') else None
    elif new_status == 'ACHIEVED' and day_log.actual_profit is None:
        day_log.actual_profit = day_log.target_profit
    elif new_status == 'PENDING':
        day_log.actual_profit = None

    if 'note' in body:
        day_log.note = (body.get('note') or '').strip()[:255]

    day_log.checked_at = timezone.now() if new_status != 'PENDING' else None
    day_log.save()

    # Recalculate future pending days if custom actual_profit or missed day occurred or requested
    if body.get('recalculate', True):
        recalculate_plan_from_logs(plan)

    return JsonResponse(_serialize_plan_detail(plan))
