from django.contrib import admin

# Register your models here.
from .models import Bank, UserFixedDeposit, PublicRate

# 1. Register the Bank model
admin.site.register(Bank)

# 2. Register the UserFixedDeposit model with custom display columns
class UserFixedDepositAdmin(admin.ModelAdmin):
    # These columns will show up in the list view
    list_display = ('user', 'bank', 'principal_amount', 'maturity_date', 'auto_renewal', 'account_number_mask')
    
    # Add filters on the right side
    list_filter = ('maturity_date', 'auto_renewal', 'bank')
    
    # Add a search bar
    search_fields = ('user__username', 'bank__name')
admin.site.register(UserFixedDeposit)
# admin.site.register(UserFixedDeposit, UserFixedDepositAdmin)

# 3. Register the PublicRate model
admin.site.register(PublicRate)