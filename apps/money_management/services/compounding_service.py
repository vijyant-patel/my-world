from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

TWO_PLACES = Decimal('0.01')


def q2(val):
    return Decimal(val).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def generate_compounding_schedule(
    principal_amount,
    rate_value,
    rate_type='DAILY_PCT',
    years=0,
    months=0,
    days=180,
    include_all_days=True,
    reinvest_rate=100,
    contribution_type='NONE',
    contribution_amount=Decimal('0.00'),
    contribution_freq='DAILY',
    start_date=None,
    **_kwargs,
):
    """
    Computes a day-by-day compounding schedule in INR (₹).
    Returns summary dict + list of daily rows.
    """
    if start_date is None:
        start_date = date.today()

    principal = Decimal(str(principal_amount))
    rate_val = Decimal(str(rate_value))
    reinvest_frac = Decimal(int(reinvest_rate)) / Decimal('100')
    contrib_amt = Decimal(str(contribution_amount or 0))

    # Convert duration (years/months/days) to calendar span, capped safely at 1825 steps (~5 years)
    total_calendar_days = max(1, int(years) * 365 + int(months) * 30 + int(days))
    total_calendar_days = min(total_calendar_days, 1825)

    # Effective daily percentage rate if weekly/monthly percentage selected
    if rate_type == 'WEEKLY_PCT':
        period_div = Decimal('7') if include_all_days else Decimal('5')
        daily_pct = (rate_val / Decimal('100')) / period_div
    elif rate_type == 'MONTHLY_PCT':
        period_div = Decimal('30') if include_all_days else Decimal('22')
        daily_pct = (rate_val / Decimal('100')) / period_div
    elif rate_type == 'DAILY_PCT':
        daily_pct = rate_val / Decimal('100')
    else:
        daily_pct = Decimal('0')

    rows = []
    balance = principal
    total_profit = Decimal('0.00')
    total_withdrawn = Decimal('0.00')
    total_contributions = Decimal('0.00')

    cur_date = start_date
    step_num = 0

    for offset in range(total_calendar_days):
        cur_date = start_date + timedelta(days=offset)
        if not include_all_days and cur_date.weekday() >= 5:
            # Skip Saturday (5) and Sunday (6)
            continue

        step_num += 1
        opening = q2(balance)

        if rate_type == 'DAILY_FIXED':
            day_profit = q2(rate_val)
        else:
            day_profit = q2(opening * daily_pct)

        reinvested = q2(day_profit * reinvest_frac)
        withdrawn_profit = q2(day_profit - reinvested)

        # Optional additional deposit / withdrawal
        contrib_delta = Decimal('0.00')
        if contribution_type in ('DEPOSIT', 'WITHDRAWAL') and contrib_amt > 0:
            apply_contrib = False
            if contribution_freq == 'DAILY':
                apply_contrib = True
            elif contribution_freq == 'WEEKLY' and step_num % 7 == 0:
                apply_contrib = True
            elif contribution_freq == 'MONTHLY' and step_num % 30 == 0:
                apply_contrib = True

            if apply_contrib:
                contrib_delta = contrib_amt if contribution_type == 'DEPOSIT' else -contrib_amt
                contrib_delta = q2(contrib_delta)

        closing = q2(max(Decimal('0.00'), opening + reinvested + contrib_delta))

        total_profit = q2(total_profit + day_profit)
        total_withdrawn = q2(total_withdrawn + withdrawn_profit)
        total_contributions = q2(total_contributions + contrib_delta)

        rows.append({
            'day_number': step_num,
            'date': cur_date,
            'opening_balance': opening,
            'target_profit': day_profit,
            'reinvested_profit': reinvested,
            'withdrawn_profit': withdrawn_profit,
            'contribution': contrib_delta,
            'expected_closing_balance': closing,
        })

        balance = closing

    end_date = rows[-1]['date'] if rows else start_date
    return {
        'rows': rows,
        'total_steps': len(rows),
        'end_date': end_date,
        'projected_final_balance': q2(balance),
        'projected_total_profit': q2(total_profit),
        'projected_withdrawn_profit': q2(total_withdrawn),
        'total_contributions': q2(total_contributions),
    }


def recalculate_plan_from_logs(plan):
    """
    Recalculates pending days of an existing CompoundingPlan starting after the last non-pending day,
    respecting any custom actual_profit entries on completed/missed days.
    """
    logs = list(plan.day_logs.order_by('day_number'))
    if not logs:
        return

    reinvest_frac = Decimal(int(plan.reinvest_rate)) / Decimal('100')
    rate_val = Decimal(str(plan.rate_value))
    if plan.rate_type == 'WEEKLY_PCT':
        period_div = Decimal('7') if plan.include_all_days else Decimal('5')
        daily_pct = (rate_val / Decimal('100')) / period_div
    elif plan.rate_type == 'MONTHLY_PCT':
        period_div = Decimal('30') if plan.include_all_days else Decimal('22')
        daily_pct = (rate_val / Decimal('100')) / period_div
    elif plan.rate_type == 'DAILY_PCT':
        daily_pct = rate_val / Decimal('100')
    else:
        daily_pct = Decimal('0')

    balance = Decimal(str(plan.principal_amount))
    total_profit = Decimal('0.00')
    total_withdrawn = Decimal('0.00')
    to_update = []

    for log in logs:
        opening = q2(balance)
        if log.status == 'ACHIEVED':
            profit_used = q2(log.actual_profit) if log.actual_profit is not None else q2(log.target_profit)
            reinv = q2(profit_used * reinvest_frac)
            withdrawn = q2(profit_used - reinv)
            closing = q2(max(Decimal('0.00'), opening + reinv + log.contribution))
            day_profit = log.target_profit
            total_profit = q2(total_profit + profit_used)
            total_withdrawn = q2(total_withdrawn + withdrawn)
        elif log.status == 'MISSED':
            profit_used = q2(log.actual_profit) if log.actual_profit is not None else Decimal('0.00')
            reinv = profit_used  # losses/slippage adjust capital directly
            withdrawn = Decimal('0.00')
            closing = q2(max(Decimal('0.00'), opening + reinv + log.contribution))
            day_profit = log.target_profit
            total_profit = q2(total_profit + profit_used)
        else:
            # PENDING: recalculate dynamically from updated running balance
            if plan.rate_type == 'DAILY_FIXED':
                day_profit = q2(rate_val)
            else:
                day_profit = q2(opening * daily_pct)
            reinv = q2(day_profit * reinvest_frac)
            withdrawn = q2(day_profit - reinv)
            closing = q2(max(Decimal('0.00'), opening + reinv + log.contribution))
            total_profit = q2(total_profit + day_profit)
            total_withdrawn = q2(total_withdrawn + withdrawn)

        if (log.opening_balance != opening or log.target_profit != day_profit or
                log.reinvested_profit != reinv or log.withdrawn_profit != withdrawn or
                log.expected_closing_balance != closing):
            log.opening_balance = opening
            log.target_profit = day_profit
            log.reinvested_profit = reinv
            log.withdrawn_profit = withdrawn
            log.expected_closing_balance = closing
            to_update.append(log)

        balance = closing

    if to_update:
        from apps.money_management.models import CompoundingDayLog
        CompoundingDayLog.objects.bulk_update(
            to_update,
            ['opening_balance', 'target_profit', 'reinvested_profit', 'withdrawn_profit', 'expected_closing_balance']
        )

    plan.projected_final_balance = q2(balance)
    plan.projected_total_profit = q2(total_profit)
    plan.projected_withdrawn_profit = q2(total_withdrawn)
    plan.save(update_fields=['projected_final_balance', 'projected_total_profit', 'projected_withdrawn_profit', 'updated_at'])
