from django.contrib import admin
from .models import ChatRoom, ChatMessage

class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ('created_at',)
    fields = ('sender', 'content', 'attachment', 'created_at')

@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'is_group', 'created_by', 'created_at', 'updated_at')
    list_filter = ('is_group', 'created_at', 'updated_at')
    search_fields = ('name', 'members__phone', 'members__name')
    filter_horizontal = ('members',)
    inlines = [ChatMessageInline]

@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'room', 'sender', 'content_snippet', 'created_at')
    list_filter = ('created_at', 'room__is_group')
    search_fields = ('content', 'sender__phone', 'sender__name')

    def content_snippet(self, obj):
        return obj.content[:50] + ('...' if len(obj.content) > 50 else '')
    content_snippet.short_description = 'Content'
