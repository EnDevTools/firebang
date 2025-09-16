from django.contrib import admin
from .models import Game, Player, Bet

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ['id', 'crash_point', 'is_active', 'created_at', 'ended_at']
    list_filter = ['is_active', 'created_at']

@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ['user', 'balance']

@admin.register(Bet)
class BetAdmin(admin.ModelAdmin):
    list_display = ['user', 'game', 'amount', 'cash_out_point', 'profit', 'placed_at']
    list_filter = ['game', 'placed_at']
