from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'date_added')
    list_filter = ('date_added', 'owner')
    search_fields = ('title', 'text')
    # The owner is set automatically from the signed-in user, so it is
    # read-only here and can only be assigned in the admin site.
    readonly_fields = ('date_added',)


class BlogUserAdmin(UserAdmin):
    """Show the posts written by each user in the admin site."""

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'is_staff',
        'post_count',
    )

    def post_count(self, obj):
        return obj.blog_posts.count()

    post_count.short_description = 'Posts written'


admin.site.unregister(User)
admin.site.register(User, BlogUserAdmin)
