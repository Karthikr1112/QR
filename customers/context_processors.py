def role_context(request):
    """Expose whether the current user has admin privileges."""
    user = getattr(request, "user", None)
    is_admin = bool(user and user.is_authenticated and (user.is_superuser or user.is_staff))
    return {"is_admin": is_admin}
