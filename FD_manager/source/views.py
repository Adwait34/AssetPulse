from rest_framework.views import APIView
from rest_framework.response import Response
from django.utils import timezone
from django.conf import settings
from .models import UserFixedDeposit
from .serializers import MaturingFDSerializer

class MaturingFDsInternalView(APIView):
    """
    Internal Endpoint for n8n to fetch maturing FDs.
    Secured by X-N8N-API-KEY header.
    """
    authentication_classes = [] # Disable standard user auth
    permission_classes = []     # Disable standard permissions

    def get(self, request):
        # 1. Security Check: Verify the API Key
        secret_key = request.headers.get('X-N8N-API-KEY')
        if secret_key != settings.N8N_API_KEY:
            return Response({"error": "Unauthorized Access"}, status=401)

        # 2. Query Logic
        today = timezone.now().date()
        
        # specific logic: Get FDs maturing TODAY that are NOT auto-renewing
        maturing_fds = UserFixedDeposit.objects.filter(
            maturity_date=today,
            auto_renewal=False
        )

        # 3. Serialize and Return
        serializer = MaturingFDSerializer(maturing_fds, many=True)
        return Response(serializer.data)