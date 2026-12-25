from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import BlogPost

User = get_user_model()


class BlogPostForm(forms.ModelForm):
    """Form used to publish a new post."""

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-input',
                    'placeholder': 'Article heading',
                    'autofocus': 'autofocus',
                }
            ),
            'text': forms.Textarea(
                attrs={
                    'class': 'form-input',
                    'placeholder': 'Full article',
                    'rows': 12,
                }
            ),
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if not title:
            raise forms.ValidationError('A post needs a title.')
        return title

    def clean_text(self):
        text = self.cleaned_data['text'].strip()
        if not text:
            raise forms.ValidationError('A post needs some text.')
        return text


class EditPostForm(forms.ModelForm):
    """Form used to edit an existing post. Only title and text are editable."""

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        widgets = {
            'title': forms.TextInput(
                attrs={'class': 'form-input', 'autofocus': 'autofocus'}
            ),
            'text': forms.Textarea(
                attrs={'class': 'form-input', 'rows': 12}
            ),
        }


class SignUpForm(UserCreationForm):
    """Small self-service sign-up form."""

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
