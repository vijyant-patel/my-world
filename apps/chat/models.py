from django.db import models
from django.conf import settings

class ChatRoom(models.Model):
    name = models.CharField(max_length=255, blank=True, help_text="Name of the group chat. Blank for direct 1-on-1 chats.")
    is_group = models.BooleanField(default=False)
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='chat_rooms')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_chat_rooms'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        if self.is_group:
            return f"Group: {self.name or 'Unnamed Group'} ({self.members.count()} members)"
        member_names = [getattr(u, 'name', None) or getattr(u, 'phone', str(u)) for u in self.members.all()[:2]]
        return f"Direct: {' & '.join(member_names)}"

    def get_display_name(self, current_user):
        """Returns the appropriate title for the room relative to the current user."""
        if self.is_group:
            return self.name or "Group Chat"
        other = self.members.exclude(id=current_user.id).first()
        if other:
            return getattr(other, 'name', '') or getattr(other, 'phone', '') or f"User #{other.id}"
        return self.name or "Direct Chat"

    def get_other_user(self, current_user):
        """Returns the other user in a 1-on-1 chat."""
        if self.is_group:
            return None
        return self.members.exclude(id=current_user.id).first()

    def get_last_message(self):
        return self.messages.order_by('-created_at').first()

    def unread_count_for(self, user):
        return self.messages.exclude(sender=user).exclude(read_by=user).count()


class ChatMessage(models.Model):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_chat_messages')
    content = models.TextField(blank=True)
    attachment = models.FileField(upload_to='chat_attachments/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_by = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='read_chat_messages', blank=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        sender_name = getattr(self.sender, 'name', None) or getattr(self.sender, 'phone', str(self.sender))
        snippet = self.content[:30] + ('...' if len(self.content) > 30 else '')
        return f"[{self.room.id}] {sender_name}: {snippet}"
