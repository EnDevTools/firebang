from django.urls import path
from . import views

urlpatterns = [
    path('game/state/', views.game_state, name='game_state'),
    path('game/bet/', views.place_bet, name='place_bet'),
    path('game/cashout/', views.cash_out, name='cash_out'),
    path('user/balance/', views.get_balance, name='get_balance'),
    path('game/bets/', views.get_bets, name='get_bets'),
]
