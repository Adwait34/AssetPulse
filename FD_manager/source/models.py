from django.db import models
from django.conf import settings
from django.utils import timezone
from cryptography.fernet import Fernet
from django_cryptography.fields import encrypt

# Using settings.AUTH_USER_MODEL is Django best practice
User = settings.AUTH_USER_MODEL

class Bank(models.Model):
    """
    A central, unique list of all banks.
    Used by both personal FDs and scraped public rates.
    """
    name = models.CharField(max_length=255, unique=True,
                            help_text="e.g., 'HDFC Bank', 'State Bank of India'")
    
    BANK_TYPE_CHOICES = [
        ('PUBLIC', 'Public Sector'),
        ('PRIVATE', 'Private Sector'),
        ('SMALL_FINANCE', 'Small Finance'),
        ('POST_OFFICE', 'Post Office'),
        ('OTHER', 'Other'),
    ]
    bank_type = models.CharField(max_length=20, choices=BANK_TYPE_CHOICES, default='OTHER')
    
    # URL for the FD rates page - your scraper will use this
    rates_url = models.URLField(max_length=1024, blank=True, null=True,
                                help_text="The URL your scraper will target")
    
    def __str__(self):
        return self.name

class UserFixedDeposit(models.Model):
    """
    The core table. Tracks an individual FD owned by a user.
    This is the primary data source for personal RAG queries.
    """
    # --- Core & Security Fields ---
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name="fixed_deposits",
                             help_text="The user who owns this FD. This is the main security link.")
    
    bank = models.ForeignKey(Bank, on_delete=models.PROTECT,
                             help_text="The bank holding this FD")
    
    # --- Sensitive Data: Handled with Encryption ---
    account_number = encrypt(
        models.CharField(
            max_length=255, 
            blank=True, null=True,
            help_text="Sensitive: FD account number (Encrypted at rest)"
            )
    )
    
    masked_account_number = models.CharField(max_length=20, blank=True, null=True,
                                         help_text="Safe for display: e.g., 'XXXX-1234'")

    # --- Financial Details ---
    nickname = models.CharField(max_length=100, blank=True, null=True,
                                help_text="A user-friendly name, e.g., 'Mom's Tax Saver'")
    principal_amount = models.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2,
                                        help_text="e.g., 7.25 for 7.25%")
    
    start_date = models.DateField()
    maturity_date = models.DateField(db_index=True, # Indexed for fast alert lookups
                                     help_text="Date the FD will mature")
    
    # Calculated at creation, good for quick display
    maturity_amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    # --- Core Use Case Fields ---
    auto_renewal = models.BooleanField(default=False, db_index=True,
                                       help_text="Is this FD set to auto-renew? (Core for alerts)")

    CUSTOMER_TYPE_CHOICES = [
        ('GENERAL', 'General'),
        ('SENIOR_CITIZEN', 'Senior Citizen'),
    ]
    customer_type = models.CharField(max_length=20, choices=CUSTOMER_TYPE_CHOICES, default='GENERAL')

    PAYOUT_CHOICES = [
        ('CUMULATIVE', 'On Maturity (Cumulative)'),
        ('MONTHLY', 'Monthly Payout'),
        ('QUARTERLY', 'Quarterly Payout'),
    ]
    payout_frequency = models.CharField(max_length=20, choices=PAYOUT_CHOICES, default='CUMULATIVE',
                                        help_text="Needed for cash-flow planning")

    # --- Timestamps & Notes ---
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-maturity_date'] # Show FDs maturing soonest first

    def __str__(self):
        return f"{self.user.username} - {self.bank.name} ({self.nickname or self.id})"
    
    def save(self, *args, **kwargs):
        # Automatically create the masked account number for safe display
        if self.account_number and len(self.account_number) > 4:
            self.masked_account_number = f"XXXX-{self.account_number[-4:]}"
        elif self.account_number:
            self.masked_account_number = "XXXX"
        
        super().save(*args, **kwargs)


class PublicRate(models.Model):
    """
    Stores a single, specific FD rate scraped from a bank's website.
    This is the primary data source for market-related RAG queries.
    """
    bank = models.ForeignKey(Bank, on_delete=models.CASCADE, related_name="public_rates")
    
    # The conditions for this specific rate
    customer_type = models.CharField(max_length=20, choices=UserFixedDeposit.CUSTOMER_TYPE_CHOICES, default='GENERAL')
    
    # Tenure bracket
    min_days = models.IntegerField(help_text="e.g., 180")
    max_days = models.IntegerField(help_text="e.g., 364")
    
    # Amount bracket (e.g., "< 2 Cr", "2 Cr to 5 Cr")
    min_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    max_amount = models.DecimalField(max_digits=12, decimal_places=2, default=20000000) # e.g., 2 Cr
    
    # The scraped rate
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    
    # Metadata
    scraped_at = models.DateTimeField(default=timezone.now, db_index=True)
    source_url = models.URLField(max_length=1024, blank=True, null=True)

    class Meta:
        # Show the newest, highest-interest rates first
        ordering = ['-scraped_at', '-interest_rate']

    def __str__(self):
        return f"{self.bank.name} | {self.min_days}-{self.max_days} days | {self.interest_rate}%"