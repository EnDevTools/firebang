from django.db import models
from django.contrib.auth.models import User
import uuid
import random

class Game(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    crash_point = models.FloatField(null=True, blank=True)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Game {self.id} - {'Active' if self.is_active else 'Ended'}"

    def generate_crash_point(self):
        e = 2**32
        h = random.randint(0, e-1)
        return max(1, (100 * e - h) / (e - h) / 100)

class Player(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=15, decimal_places=8, default=0.00100000)
    
    def __str__(self):
        return self.user.username

class Bet(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    game = models.ForeignKey(Game, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=15, decimal_places=8)
    cash_out_point = models.FloatField(null=True, blank=True)
    profit = models.DecimalField(max_digits=15, decimal_places=8, null=True, blank=True)
    placed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - ${self.amount}"
