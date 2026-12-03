from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    # Full Page View
    path('', views.chat_home, name='chat_home'),
    
    # API endpoints
    path('api/rooms/', views.api_rooms, name='api_rooms'),
    path('api/rooms/direct/<int:user_id>/', views.api_get_or_create_direct_room, name='api_direct_room'),
    path('api/rooms/group/', views.api_create_group, name='api_create_group'),
    path('api/rooms/<int:room_id>/messages/', views.api_room_messages, name='api_room_messages'),
    path('api/rooms/<int:room_id>/send/', views.api_send_message, name='api_send_message'),
    path('api/users/search/', views.api_search_users, name='api_search_users'),
]
