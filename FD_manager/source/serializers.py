from rest_framework import serializers
from .models import UserFixedDeposit

class MaturingFDSerializer(serializers.ModelSerializer):
    # Flatten the data so n8n can access it easily (e.g., user.email -> user_email)
    user_email = serializers.EmailField(source='user.email')
    user_name = serializers.CharField(source='user.first_name')
    bank_name = serializers.CharField(source='bank.name')

    class Meta:
        model = UserFixedDeposit
        fields = [
            'id', 
            'user_email', 
            'user_name', 
            'bank_name', 
            'principal_amount', 
            'maturity_amount', 
            'maturity_date',
            'masked_account_number' # Send the masked number, never the encrypted one
        ]