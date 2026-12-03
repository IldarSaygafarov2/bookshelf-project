from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(['GET'])
def get_user_cart(request):
    return Response({})


@api_view(['POST'])
def add_to_cart(request):
    return Response({})


@api_view(['DELETE', 'PATCH'])
def update_delete_cart_item(request, cart_item_id):
    return Response({})


@api_view(['POST', 'GET'])
def get_create_orders(request):
    return Response({})


@api_view(['GET'])
def get_order_detail(request, order_id):
    return Response({})


@api_view(['POST'])
def cancel_order(request, order_id):
    return Response({})


@api_view(['PATCH'])
def update_order_status(request, order_id):
    return Response({})