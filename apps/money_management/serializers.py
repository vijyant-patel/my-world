from rest_framework import serializers
from .models import (
    MoneyAccount, MoneyCategory, MoneyTransaction, FinancialContact,
    Debt, DebtPayment, FinancialGoal, PlannedPurchase, IncomeSource
)


class MoneyAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = MoneyAccount
        fields = '__all__'
        read_only_fields = ['user', 'created_at', 'updated_at']


class MoneyCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MoneyCategory
        fields = '__all__'
        read_only_fields = ['user']


class MoneyTransactionSerializer(serializers.ModelSerializer):
    account = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = MoneyTransaction
        fields = '__all__'
        read_only_fields = ['user', 'created_at']


class FinancialContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialContact
        fields = '__all__'
        read_only_fields = ['user', 'created_at']


class DebtPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = DebtPayment
        fields = '__all__'
        read_only_fields = ['created_at']


class DebtSerializer(serializers.ModelSerializer):
    contact_name = serializers.SerializerMethodField()
    person_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    payments = serializers.SerializerMethodField()

    class Meta:
        model = Debt
        fields = '__all__'
        read_only_fields = ['user', 'created_at', 'updated_at']

    def get_contact_name(self, obj):
        return obj.contact.name if obj.contact else ""

    def get_payments(self, obj):
        qs = obj.payments.order_by('payment_date', 'created_at')
        return [
            {
                'id': p.id,
                'amount': float(p.amount),
                'kind': 'ADD_MORE' if p.principal_allocated < 0 else 'SETTLE',
                'payment_date': p.payment_date.isoformat(),
                'notes': p.notes,
                'created_at': p.created_at.isoformat(),
            }
            for p in qs
        ]


class FinancialGoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialGoal
        fields = '__all__'
        read_only_fields = ['user', 'created_at']


class PlannedPurchaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlannedPurchase
        fields = '__all__'
        read_only_fields = ['user', 'created_at']


class IncomeSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncomeSource
        fields = '__all__'
        read_only_fields = ['user', 'created_at']
