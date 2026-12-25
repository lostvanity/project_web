from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BlogPostForm, EditPostForm, SignUpForm
from .models import BlogPost


def signup(request):
    """Create an account so visitors can publish their own posts."""
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('blogs:home')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})


def home(request):
    """Public homepage: who the author is, plus every post by date."""
    posts = BlogPost.objects.select_related('owner').all()
    return render(request, 'blogs/home.html', {'posts': posts})


def post_detail(request, pk):
    """Public post page - any visitor can read it without signing in."""
    post = get_object_or_404(BlogPost, pk=pk)
    return render(request, 'blogs/post_detail.html', {'post': post})


@login_required
def new_post(request):
    """Publish a new post. The owner is set to the signed-in user."""
    if request.method == 'POST':
        form = BlogPostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.owner = request.user
            post.save()
            return redirect('blogs:post_detail', pk=post.pk)
    else:
        form = BlogPostForm()
    return render(request, 'blogs/new_post.html', {'form': form})


@login_required
def edit_post(request, pk):
    """Edit an existing post. Only the owner may do this."""
    post = get_object_or_404(BlogPost, pk=pk)

    # Check the signed-in user against the post owner *before* the form
    # is processed, so a refused request never touches the post.
    if post.owner_id != request.user.id:
        raise PermissionDenied(
            'You can only edit posts that you wrote.'
        )

    if request.method == 'POST':
        form = EditPostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            return redirect('blogs:post_detail', pk=post.pk)
    else:
        form = EditPostForm(instance=post)
    return render(request, 'blogs/edit_post.html', {'form': form, 'post': post})


@require_POST
@login_required
def delete_post(request, pk):
    """Delete a post - owner only."""
    post = get_object_or_404(BlogPost, pk=pk)
    if post.owner_id != request.user.id:
        raise PermissionDenied('You can only delete posts that you wrote.')
    post.delete()
    return redirect('blogs:home')
