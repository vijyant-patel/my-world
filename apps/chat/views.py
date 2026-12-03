from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Max, Count
from django.utils.timezone import localtime
import json

from .models import ChatRoom, ChatMessage

User = get_user_model()


@login_required
def chat_home(request):
    """Full-page WhatsApp/Slack style chat dashboard."""
    # Pre-fetch rooms for initial render
    rooms = request.user.chat_rooms.all().order_by('-updated_at')
    context = {
        'rooms': rooms,
        'current_user': request.user,
    }
    return render(request, 'chat/index.html', context)


@login_required
def api_rooms(request):
    """Returns JSON list of all chat conversations for the current user."""
    user = request.user
    rooms = user.chat_rooms.all().order_by('-updated_at')
    
    data = []
    for room in rooms:
        last_msg = room.get_last_message()
        last_msg_text = ""
        last_msg_time = ""
        last_msg_sender = ""
        
        if last_msg:
            last_msg_text = last_msg.content or ("[Attachment]" if last_msg.attachment else "")
            last_msg_time = localtime(last_msg.created_at).strftime('%I:%M %p')
            last_msg_sender = "You" if last_msg.sender == user else (getattr(last_msg.sender, 'name', '') or getattr(last_msg.sender, 'phone', ''))
            
        display_name = room.get_display_name(user)
        unread_count = room.unread_count_for(user)
        
        # Initials for avatar
        initials = "".join([part[0].upper() for part in display_name.split()[:2]]) if display_name else "?"
        
        data.append({
            'id': room.id,
            'name': display_name,
            'is_group': room.is_group,
            'member_count': room.members.count(),
            'initials': initials,
            'last_message': last_msg_text,
            'last_sender': last_msg_sender,
            'last_time': last_msg_time,
            'unread_count': unread_count,
            'updated_at': room.updated_at.isoformat(),
        })
        
    return JsonResponse({'rooms': data})


@login_required
@require_http_methods(["POST"])
def api_get_or_create_direct_room(request, user_id):
    """Finds an existing direct (1-on-1) chat with user_id or creates a new one."""
    current_user = request.user
    if current_user.id == int(user_id):
        return JsonResponse({'error': 'Cannot start a direct chat with yourself.'}, status=400)
        
    target_user = get_object_or_404(User, id=user_id)
    
    # Check if a 1-on-1 non-group room already exists between these 2 users
    existing_room = ChatRoom.objects.filter(is_group=False)\
        .filter(members=current_user)\
        .filter(members=target_user)\
        .annotate(num_members=Count('members'))\
        .filter(num_members=2)\
        .first()
        
    if existing_room:
        return JsonResponse({
            'room_id': existing_room.id,
            'name': existing_room.get_display_name(current_user),
            'is_new': False,
        })
        
    # Create new 1-on-1 room
    new_room = ChatRoom.objects.create(
        is_group=False,
        created_by=current_user
    )
    new_room.members.add(current_user, target_user)
    
    return JsonResponse({
        'room_id': new_room.id,
        'name': new_room.get_display_name(current_user),
        'is_new': True,
    })


@login_required
@require_http_methods(["POST"])
def api_create_group(request):
    """Creates a new group chat room."""
    try:
        body = json.loads(request.body.decode('utf-8'))
    except Exception:
        body = request.POST
        
    name = body.get('name', '').strip()
    member_ids = body.get('member_ids', [])
    
    if not name:
        return JsonResponse({'error': 'Group name is required.'}, status=400)
        
    room = ChatRoom.objects.create(
        name=name,
        is_group=True,
        created_by=request.user
    )
    
    room.members.add(request.user)
    if member_ids:
        users_to_add = User.objects.filter(id__in=member_ids)
        for u in users_to_add:
            room.members.add(u)
            
    return JsonResponse({
        'room_id': room.id,
        'name': room.name,
        'member_count': room.members.count(),
    })


@login_required
def api_room_messages(request, room_id):
    """Fetches messages for a given room. Supports incremental polling via `since_id`."""
    room = get_object_or_404(ChatRoom, id=room_id)
    if not room.members.filter(id=request.user.id).exists():
        return HttpResponseForbidden("You are not a member of this chat room.")
        
    since_id = request.GET.get('since_id')
    messages_qs = room.messages.select_related('sender').all()
    
    if since_id and since_id.isdigit():
        messages_qs = messages_qs.filter(id__gt=int(since_id))
    else:
        # Initial load: latest 100 messages
        total = messages_qs.count()
        if total > 100:
            messages_qs = messages_qs[total - 100:]
            
    # Mark messages as read by current user
    unread_messages = [m for m in messages_qs if m.sender != request.user and request.user not in m.read_by.all()]
    for m in unread_messages:
        m.read_by.add(request.user)
        
    messages_data = []
    for m in messages_qs:
        sender_display = getattr(m.sender, 'name', '') or getattr(m.sender, 'phone', f"User #{m.sender.id}")
        local_time = localtime(m.created_at)
        
        messages_data.append({
            'id': m.id,
            'sender_id': m.sender.id,
            'sender_name': sender_display,
            'is_me': (m.sender.id == request.user.id),
            'content': m.content,
            'attachment_url': m.attachment.url if m.attachment else None,
            'attachment_name': m.attachment.name.split('/')[-1] if m.attachment else None,
            'time': local_time.strftime('%I:%M %p'),
            'date': local_time.strftime('%b %d, %Y'),
            'read_count': m.read_by.count(),
        })
        
    # Room info
    member_names = [getattr(u, 'name', '') or getattr(u, 'phone', '') for u in room.members.all()]
    
    return JsonResponse({
        'room': {
            'id': room.id,
            'name': room.get_display_name(request.user),
            'is_group': room.is_group,
            'member_count': room.members.count(),
            'members': member_names,
        },
        'messages': messages_data,
    })


@login_required
@require_http_methods(["POST"])
def api_send_message(request, room_id):
    """Sends a message to room_id."""
    room = get_object_or_404(ChatRoom, id=room_id)
    if not room.members.filter(id=request.user.id).exists():
        return HttpResponseForbidden("You are not a member of this chat room.")
        
    content = request.POST.get('content', '').strip()
    attachment = request.FILES.get('attachment')
    
    if not content and not attachment:
        return JsonResponse({'error': 'Message or attachment is required.'}, status=400)
        
    msg = ChatMessage.objects.create(
        room=room,
        sender=request.user,
        content=content,
        attachment=attachment
    )
    # Mark read by sender
    msg.read_by.add(request.user)
    
    # Touch room to update timestamp
    room.save()
    
    local_time = localtime(msg.created_at)
    sender_display = getattr(request.user, 'name', '') or getattr(request.user, 'phone', f"User #{request.user.id}")
    
    return JsonResponse({
        'id': msg.id,
        'sender_id': request.user.id,
        'sender_name': sender_display,
        'is_me': True,
        'content': msg.content,
        'attachment_url': msg.attachment.url if msg.attachment else None,
        'attachment_name': msg.attachment.name.split('/')[-1] if msg.attachment else None,
        'time': local_time.strftime('%I:%M %p'),
        'date': local_time.strftime('%b %d, %Y'),
    })


@login_required
def api_search_users(request):
    """Search registered users to start a new chat or add to group."""
    q = request.GET.get('q', '').strip()
    users_qs = User.objects.exclude(id=request.user.id)
    
    if q:
        users_qs = users_qs.filter(Q(phone__icontains=q) | Q(name__icontains=q))
        
    results = []
    for u in users_qs[:20]:
        display = getattr(u, 'name', '') or getattr(u, 'phone', '')
        phone = getattr(u, 'phone', '')
        initials = "".join([p[0].upper() for p in display.split()[:2]]) if display else "?"
        results.append({
            'id': u.id,
            'name': display,
            'phone': phone,
            'initials': initials,
        })
        
    return JsonResponse({'users': results})
