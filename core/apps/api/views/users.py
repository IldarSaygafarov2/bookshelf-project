from rest_framework import generics
from rest_framework.decorators import api_view
from rest_framework.response import Response
from core.apps.api.serializers import users as users_serializers
from django.contrib.auth import get_user_model

User = get_user_model()

class UserRegistrationView(generics.CreateAPIView):
    serializer_class = users_serializers.UserRegistrationSerializer



@api_view(['GET', 'PATCH'])
def get_update_user(request):
    return Response({})

