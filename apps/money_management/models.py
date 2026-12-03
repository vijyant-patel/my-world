from django.db import models
from django.conf import settings
from decimal import Decimal
from django.core.validators import MinValueValidator

class MoneyAccount(models.Model):
    ACCOUNT_TYPES = [
        ('CASH', 'Cash'),
        ('BANK', 'Bank Account'),
        ('SAVINGS', 'Savings Account'),
        ('WALLET', 'Digital Wallet'),
        ('CREDIT_CARD', 'Credit Card'),
        ('INVESTMENT', 'Investment Account'),
        ('LOAN', 'Loan Account'),
        ('OTHER', 'Other')
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='money_accounts')
    name = models.CharField(max_length=255)
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES, default='BANK')
    institution = models.CharField(max_length=255, blank=True)
    balance = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    currency = models.CharField(max_length=10, default='INR')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.get_account_type_display()})"

class MoneyCategory(models.Model):
    CATEGORY_TYPES = [
        ('INCOME', 'Income'),
        ('EXPENSE', 'Expense')
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='money_categories')
    name = models.CharField(max_length=100)
    category_type = models.CharField(max_length=10, choices=CATEGORY_TYPES)
    icon = models.CharField(max_length=50, blank=True)
    color = models.CharField(max_length=20, blank=True)

    class Meta:
        verbose_name_plural = 'Money categories'
        unique_together = ('user', 'name', 'category_type')

    def __str__(self):
        return f"{self.name} ({self.category_type})"

class FinancialContact(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='financial_contacts')
    name = models.CharField(max_length=255)
    relationship = models.CharField(max_length=100, blank=True)
    contact_info = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Debt(models.Model):
    DEBT_TYPES = [
        ('I_OWE', 'I owe someone (Borrowing)'),
        ('OWED_TO_ME', 'Someone owes me (Lending)')
    ]
    INTEREST_TYPES = [
        ('NONE', 'No Interest'),
        ('SIMPLE_YEARLY', 'Simple Annual Interest'),
        ('SIMPLE_MONTHLY', 'Simple Monthly Interest'),
        ('FIXED', 'Fixed Interest Amount'),
        ('EMI', 'Amortized EMI')
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='debts')
    name = models.CharField(max_length=255)
    debt_type = models.CharField(max_length=20, choices=DEBT_TYPES, default='I_OWE')
    contact = models.ForeignKey(FinancialContact, on_delete=models.SET_NULL, null=True, blank=True, related_name='debts')
    
    original_principal = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))])
    outstanding_principal = models.DecimalField(max_digits=15, decimal_places=2)
    
    interest_type = models.CharField(max_length=20, choices=INTEREST_TYPES, default='NONE')
    interest_rate = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'), help_text="Percentage or Fixed Amount")
    
    borrowing_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    expected_monthly_payment = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    
    is_closed = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.outstanding_principal}"

class DebtPayment(models.Model):
    debt = models.ForeignKey(Debt, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    principal_allocated = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    interest_allocated = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    payment_date = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment of {self.amount} for {self.debt.name}"

class IncomeSource(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='income_sources')
    name = models.CharField(max_length=255, default='Salary')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    expected_date = models.IntegerField(help_text="Day of the month (1-31)")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.amount}"

class MoneyTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('INCOME', 'Income'),
        ('EXPENSE', 'Expense'),
        ('TRANSFER', 'Transfer'),
        ('DEBT_PAYMENT', 'Debt Payment')
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transactions')
    account = models.ForeignKey(MoneyAccount, on_delete=models.CASCADE, related_name='transactions')
    category = models.ForeignKey(MoneyCategory, on_delete=models.SET_NULL, null=True, blank=True)
    debt_payment = models.ForeignKey(DebtPayment, on_delete=models.SET_NULL, null=True, blank=True)
    
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    date = models.DateTimeField()
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new and self.account:
            if self.transaction_type == 'INCOME':
                self.account.balance += self.amount
            elif self.transaction_type in ['EXPENSE', 'DEBT_PAYMENT', 'TRANSFER']:
                self.account.balance -= self.amount
            self.account.save()

    def __str__(self):
        return f"{self.transaction_type} - {self.amount} on {self.date.date()}"

class FinancialGoal(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='financial_goals')
    name = models.CharField(max_length=255)
    target_amount = models.DecimalField(max_digits=15, decimal_places=2)
    current_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    target_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class PlannedPurchase(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='planned_purchases')
    name = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=15, decimal_places=2)
    saved_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    target_date = models.DateField(null=True, blank=True)
    priority = models.CharField(max_length=10, choices=[('LOW', 'Low'), ('MEDIUM', 'Medium'), ('HIGH', 'High'), ('CRITICAL', 'Critical')], default='MEDIUM')
    affordability_status = models.CharField(max_length=50, blank=True) # e.g. "Affordable", "Save for 4 months"
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class CompoundingPlan(models.Model):
    RATE_TYPE_CHOICES = [
        ('DAILY_PCT', 'Daily (%)'),
        ('WEEKLY_PCT', 'Weekly (%)'),
        ('MONTHLY_PCT', 'Monthly (%)'),
        ('DAILY_FIXED', 'Fixed Daily (₹)'),
    ]
    CONTRIBUTION_TYPE_CHOICES = [
        ('NONE', 'None'),
        ('DEPOSIT', 'Deposits'),
        ('WITHDRAWAL', 'Withdrawals'),
    ]
    CONTRIBUTION_FREQ_CHOICES = [
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='compounding_plans')
    name = models.CharField(max_length=255, default='Daily Target Challenge')
    principal_amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal('1.00'))])
    rate_value = models.DecimalField(max_digits=10, decimal_places=4)
    rate_type = models.CharField(max_length=20, choices=RATE_TYPE_CHOICES, default='DAILY_PCT')

    years = models.IntegerField(default=0)
    months = models.IntegerField(default=0)
    days = models.IntegerField(default=180)

    include_all_days = models.BooleanField(default=True)
    reinvest_rate = models.IntegerField(default=100)

    contribution_type = models.CharField(max_length=15, choices=CONTRIBUTION_TYPE_CHOICES, default='NONE')
    contribution_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    contribution_freq = models.CharField(max_length=15, choices=CONTRIBUTION_FREQ_CHOICES, default='DAILY')

    start_date = models.DateField()
    projected_final_balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    projected_total_profit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    projected_withdrawn_profit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    total_steps = models.IntegerField(default=0)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} (₹{self.principal_amount} @ {self.rate_value})"


class CompoundingDayLog(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ACHIEVED', 'Achieved'),
        ('MISSED', 'Missed'),
    ]

    plan = models.ForeignKey(CompoundingPlan, on_delete=models.CASCADE, related_name='day_logs')
    day_number = models.IntegerField()
    date = models.DateField()

    opening_balance = models.DecimalField(max_digits=18, decimal_places=2)
    target_profit = models.DecimalField(max_digits=18, decimal_places=2)
    reinvested_profit = models.DecimalField(max_digits=18, decimal_places=2)
    withdrawn_profit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    contribution = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    expected_closing_balance = models.DecimalField(max_digits=18, decimal_places=2)

    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    actual_profit = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['day_number']
        unique_together = ('plan', 'day_number')

    def __str__(self):
        return f"{self.plan.name} - Day {self.day_number} ({self.status})"
