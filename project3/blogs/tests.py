"""Tests for the access rules described in the assignment."""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import BlogPost


class BlogAccessRuleTests(TestCase):
    """The three scenarios from the 'Who can change a post?' slide."""

    def setUp(self):
        self.mina = User.objects.create_user(
            username='mina', password='mina-pass-123', email='mina@example.com'
        )
        self.kai = User.objects.create_user(
            username='kai', password='kai-pass-123', email='kai@example.com'
        )
        self.post = BlogPost.objects.create(
            title='First post',
            text='Hello world, this is the very first article.',
            owner=self.mina,
        )

    # --- Guest -----------------------------------------------------------

    def test_guest_can_read_homepage(self):
        response = self.client.get(reverse('blogs:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'First post')

    def test_guest_can_read_a_post(self):
        response = self.client.get(
            reverse('blogs:post_detail', args=[self.post.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Hello world')

    def test_guest_is_asked_to_sign_in_to_add_a_post(self):
        response = self.client.get(reverse('blogs:new_post'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_guest_is_asked_to_sign_in_to_edit_a_post(self):
        response = self.client.get(
            reverse('blogs:edit_post', args=[self.post.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    # --- Mina, signed in -------------------------------------------------

    def test_mina_can_publish_a_post(self):
        self.client.login(username='mina', password='mina-pass-123')
        response = self.client.post(
            reverse('blogs:new_post'),
            {'title': 'Second post', 'text': 'Another short article.'},
        )
        self.assertEqual(response.status_code, 302)
        new_post = BlogPost.objects.get(title='Second post')
        self.assertEqual(new_post.owner, self.mina)

    def test_mina_can_edit_her_own_post(self):
        self.client.login(username='mina', password='mina-pass-123')
        response = self.client.post(
            reverse('blogs:edit_post', args=[self.post.pk]),
            {'title': 'First post - edited', 'text': self.post.text},
        )
        self.assertEqual(response.status_code, 302)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'First post - edited')
        self.assertEqual(self.post.owner, self.mina)

    # --- Kai, signed in --------------------------------------------------

    def test_kai_cannot_edit_minas_post(self):
        self.client.login(username='kai', password='kai-pass-123')
        response = self.client.post(
            reverse('blogs:edit_post', args=[self.post.pk]),
            {'title': 'Hijacked title', 'text': 'Changed by someone else.'},
        )
        self.assertEqual(response.status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'First post')
        self.assertEqual(self.post.text, 'Hello world, this is the very first article.')

    def test_kai_cannot_see_the_edit_form_of_minas_post(self):
        self.client.login(username='kai', password='kai-pass-123')
        response = self.client.get(
            reverse('blogs:edit_post', args=[self.post.pk])
        )
        self.assertEqual(response.status_code, 403)

    # --- Data integrity --------------------------------------------------

    def test_post_and_owner_survive_a_reload(self):
        self.client.login(username='mina', password='mina-pass-123')
        self.client.post(
            reverse('blogs:edit_post', args=[self.post.pk]),
            {'title': 'Persisted title', 'text': 'Persisted text.'},
        )
        response = self.client.get(
            reverse('blogs:post_detail', args=[self.post.pk])
        )
        self.assertContains(response, 'Persisted title')
        self.assertContains(response, 'mina')

    def test_homepage_lists_posts_newest_first(self):
        older = BlogPost.objects.create(
            title='Older', text='Older text', owner=self.kai
        )
        response = self.client.get(reverse('blogs:home'))
        titles = [p.title for p in response.context['posts']]
        self.assertEqual(titles, ['Older', 'First post'])
        self.assertTrue(response.context['posts'][0].pk == older.pk)
