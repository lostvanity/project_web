from django.conf import settings
from django.db import models
from django.urls import reverse


class BlogPost(models.Model):
    """A single article published on the blog."""

    title = models.CharField(max_length=200, help_text='Article heading')
    text = models.TextField(help_text='Full article')
    date_added = models.DateTimeField(
        auto_now_add=True, help_text='When it was created'
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blog_posts',
        help_text='The user who wrote it',
    )

    class Meta:
        ordering = ['-date_added']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('blogs:post_detail', args=[self.pk])
