from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from game import views as game_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', game_views.index, name='index'),
    path('register/', game_views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='game/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('api/', include('game.urls')),
]
