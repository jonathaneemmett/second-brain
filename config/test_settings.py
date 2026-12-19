import os

os.environ["DJANGO_SECRET_KEY"] = "test-only-not-a-secret"
os.environ["DJANGO_DEBUG"] = "false"

from .settings import *  # noqa: E402, F401, F403
