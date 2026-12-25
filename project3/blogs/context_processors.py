from django.conf import settings


def blog_context(request):
    """Make the site and author details from settings available on every page."""
    return {
        'blog_site_name': settings.BLOG_SITE_NAME,
        'blog_author_name': settings.BLOG_AUTHOR_NAME,
        'blog_author_title': settings.BLOG_AUTHOR_TITLE,
        'blog_author_bio': settings.BLOG_AUTHOR_BIO,
        'blog_student_id': settings.BLOG_STUDENT_ID,
        'blog_school': settings.BLOG_SCHOOL,
        'blog_major': settings.BLOG_MAJOR,
        'blog_year': settings.BLOG_YEAR,
        'blog_footer_text': settings.BLOG_FOOTER_TEXT,
    }
