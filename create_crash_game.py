import os
import zipfile
import sys

def create_django_crash_game():
    # Create project structure
    project_structure = {
        'requirements.txt': """Django==4.2.7
channels==4.0.0
channels-redis==4.1.0
redis==5.0.1
pytest==7.4.3
pytest-asyncio==0.21.1""",

        'crash_game/__init__.py': '',

        'crash_game/settings.py': """import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-crash-game-secret-key-12345'

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'channels',
    'game',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'crash_game.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

ASGI_APPLICATION = 'crash_game.asgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    },
}

LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'
""",

        'crash_game/urls.py': """from django.contrib import admin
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
""",

        'crash_game/wsgi.py': """import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'crash_game.settings')

application = get_wsgi_application()
""",

        'crash_game/asgi.py': """import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'crash_game.settings')

application = get_asgi_application()
""",

        'game/__init__.py': '',

        'game/apps.py': """from django.apps import AppConfig

class GameConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'game'
""",

        'game/models.py': """from django.db import models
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
""",

        'game/admin.py': """from django.contrib import admin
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
""",

        'game/views.py': """from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
import json
from .models import Game, Bet, Player
from django.utils import timezone
from django.db.models import Sum
import time
import random

def index(request):
    return render(request, 'game/index.html')

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            Player.objects.create(user=user, balance=0.00100000)
            login(request, user)
            return redirect('index')
    else:
        form = UserCreationForm()
    return render(request, 'game/register.html', {'form': form})

@require_http_methods(["GET"])
def game_state(request):
    # Get current game or create a new one
    current_game = Game.objects.filter(is_active=True).first()
    
    if not current_game:
        # Create new game with a random crash point
        crash_point = random.uniform(1.1, 10.0)  # Random crash between 1.1x and 10x
        current_game = Game.objects.create(
            crash_point=crash_point,
            is_active=True
        )
        print(f"Created new game with crash point: {crash_point}")
    
    # Calculate current multiplier based on game creation time
    current_multiplier = 1.0
    if current_game.is_active:
        elapsed_time = time.time() - current_game.created_at.timestamp()
        current_multiplier = 1.0 + (elapsed_time * 0.5)
        
        # Check if game should crash
        if current_multiplier >= current_game.crash_point:
            current_multiplier = current_game.crash_point
            current_game.is_active = False
            current_game.ended_at = timezone.now()
            current_game.save()
            print(f"Game crashed at: {current_multiplier}x")
    
    # Get all bets for current game
    bets = Bet.objects.filter(game=current_game).select_related('user')
    bet_list = []
    for bet in bets:
        bet_list.append({
            'username': bet.user.username,
            'amount': float(bet.amount),
            'cash_out_point': float(bet.cash_out_point) if bet.cash_out_point else None,
            'profit': float(bet.profit) if bet.profit else None
        })
    
    # Calculate total bankroll
    total_bankroll = Player.objects.aggregate(total=Sum('balance'))['total'] or 0
    
    response_data = {
        'game_id': str(current_game.id),
        'status': 'active' if current_game.is_active else 'ended',
        'crash_point': float(current_game.crash_point),
        'current_multplier': current_multiplier,
        'bets': bet_list,
        'total_bankroll': float(total_bankroll),
        'total_bets': len(bet_list),
        'total_bet_amount': float(bets.aggregate(total=Sum('amount'))['total'] or 0)
    }
    
    print(f"Game state response: {response_data}")
    return JsonResponse(response_data)

@login_required
@require_http_methods(["POST"])
@csrf_exempt
def place_bet(request):
    try:
        data = json.loads(request.body)
        amount = float(data.get('amount', 0))
        
        if amount <= 0:
            return JsonResponse({'error': 'Invalid bet amount'}, status=400)
        
        # Check if user has enough balance
        player = Player.objects.get(user=request.user)
        if player.balance < amount:
            return JsonResponse({'error': 'Insufficient balance'}, status=400)
        
        # Get current game
        current_game = Game.objects.filter(is_active=True).first()
        if not current_game:
            return JsonResponse({'error': 'No active game'}, status=400)
        
        # Deduct bet amount from balance
        player.balance -= amount
        player.save()
        
        # Create bet
        bet = Bet.objects.create(
            user=request.user,
            game=current_game,
            amount=amount
        )
        
        return JsonResponse({
            'bet_id': str(bet.id),
            'message': 'Bet placed successfully',
            'new_balance': float(player.balance)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Player.DoesNotExist:
        return JsonResponse({'error': 'Player profile not found'}, status=400)

@login_required
@require_http_methods(["POST"])
@csrf_exempt
def cash_out(request):
    try:
        data = json.loads(request.body)
        bet_id = data.get('bet_id')
        current_multiplier = float(data.get('current_multiplier', 1))
        
        # Find the bet
        try:
            bet = Bet.objects.get(id=bet_id, user=request.user)
        except Bet.DoesNotExist:
            return JsonResponse({'error': 'Bet not found'}, status=404)
        
        if bet.cash_out_point is not None:
            return JsonResponse({'error': 'Already cashed out'}, status=400)
        
        # Update bet with cash out details
        bet.cash_out_point = current_multiplier
        bet.profit = bet.amount * current_multiplier - bet.amount
        bet.save()
        
        # Add winnings to player balance
        player = Player.objects.get(user=request.user)
        player.balance += bet.amount * current_multiplier
        player.save()
        
        return JsonResponse({
            'message': 'Cashed out successfully',
            'profit': float(bet.profit),
            'new_balance': float(player.balance)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Player.DoesNotExist:
        return JsonResponse({'error': 'Player profile not found'}, status=400)

@login_required
@require_http_methods(["GET"])
def get_balance(request):
    try:
        player = Player.objects.get(user=request.user)
        return JsonResponse({'balance': float(player.balance)})
    except Player.DoesNotExist:
        return JsonResponse({'error': 'Player profile not found'}, status=400)

@require_http_methods(["GET"])
def get_bets(request):
    try:
        current_game = Game.objects.filter(is_active=True).first()
        if not current_game:
            return JsonResponse({'bets': [], 'total_bets': 0, 'total_bet_amount': 0})
        
        bets = Bet.objects.filter(game=current_game).select_related('user')
        bet_list = []
        for bet in bets:
            bet_list.append({
                'username': bet.user.username,
                'amount': float(bet.amount),
                'cash_out_point': float(bet.cash_out_point) if bet.cash_out_point else None,
                'profit': float(bet.profit) if bet.profit else None
            })
        
        return JsonResponse({
            'bets': bet_list,
            'total_bets': len(bet_list),
            'total_bet_amount': float(bets.aggregate(total=Sum('amount'))['total'] or 0)
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
""",

        'game/urls.py': """from django.urls import path
from . import views

urlpatterns = [
    path('game/state/', views.game_state, name='game_state'),
    path('game/bet/', views.place_bet, name='place_bet'),
    path('game/cashout/', views.cash_out, name='cash_out'),
    path('user/balance/', views.get_balance, name='get_balance'),
    path('game/bets/', views.get_bets, name='get_bets'),
]
""",

        'game/templates/game/index.html': """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Crash Game</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #0d1117;
            color: #c9d1d9;
        }
        .navbar {
            background-color: #161b22;
            color: white;
            padding: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #30363d;
        }
        .navbar a {
            color: #58a6ff;
            text-decoration: none;
            margin: 0 10px;
        }
        .navbar a:hover {
            text-decoration: underline;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        .balance {
            background-color: #238636;
            color: white;
            padding: 5px 10px;
            border-radius: 5px;
            font-weight: bold;
        }
        .game-area {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 20px;
        }
        .game-container {
            background: #161b22;
            border-radius: 8px;
            padding: 20px;
            border: 1px solid #30363d;
        }
        .bets-container {
            background: #161b22;
            border-radius: 8px;
            padding: 20px;
            border: 1px solid #30363d;
            max-height: 600px;
            overflow-y: auto;
        }
        .multiplier-display {
            font-size: 48px;
            font-weight: bold;
            margin: 20px 0;
            color: #3fb950;
            text-align: center;
            transition: color 0.3s;
        }
        .controls {
            display: flex;
            justify-content: center;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }
        input, button {
            padding: 12px 20px;
            border: 1px solid #30363d;
            border-radius: 6px;
            font-size: 16px;
        }
        input {
            width: 120px;
            background-color: #0d1117;
            color: #c9d1d9;
        }
        input:focus {
            outline: none;
            border-color: #58a6ff;
        }
        button {
            background-color: #238636;
            color: white;
            cursor: pointer;
            transition: background-color 0.3s;
            border: none;
        }
        button:hover {
            background-color: #2ea043;
        }
        button:disabled {
            background-color: #484f58;
            cursor: not-allowed;
        }
        .bets-list {
            margin-top: 20px;
        }
        .bet-item {
            padding: 10px;
            border-bottom: 1px solid #30363d;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .bet-username {
            font-weight: bold;
            color: #58a6ff;
        }
        .bet-amount {
            color: #f0f6fc;
        }
        .bet-profit {
            color: #3fb950;
            font-weight: bold;
        }
        .bet-loss {
            color: #f85149;
            font-weight: bold;
        }
        .bet-pending {
            color: #8b949e;
            font-style: italic;
        }
        .bankroll-info {
            background-color: #161b22;
            padding: 15px;
            border-radius: 6px;
            margin-bottom: 15px;
            border: 1px solid #30363d;
        }
        .bankroll-title {
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 10px;
            color: #58a6ff;
        }
        .bankroll-stats {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
        }
        .stat-item {
            display: flex;
            flex-direction: column;
        }
        .stat-label {
            font-size: 12px;
            color: #8b949e;
        }
        .stat-value {
            font-size: 16px;
            font-weight: bold;
            color: #f0f6fc;
        }
        .bets-header {
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 15px;
            color: #58a6ff;
            text-align: center;
        }
        .bet-cashout {
            color: #ffd33d;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="navbar">
        <div>
            <a href="/">Crash Game</a>
        </div>
        <div>
            <span class="balance">Balance: <span id="user-balance">0.00100000</span> BTC</span>
            <a href="/logout">Logout</a>
        </div>
    </div>

    <div class="container">
        <div class="game-area">
            <div class="game-container">
                <h1 style="text-align: center; color: #58a6ff; margin-bottom: 30px;">Crash Game</h1>
                
                <div class="multiplier-display" id="multiplier">1.00x</div>
                
                <div class="controls">
                    <input type="number" id="betAmount" placeholder="Bet amount" min="0.00000001" step="0.00000001" value="0.00001000">
                    <button id="placeBet">Place Bet</button>
                    <button id="cashOut" disabled>Cash Out</button>
                </div>
                
                <div style="text-align: center; margin-top: 30px;">
                    <div style="color: #8b949e; font-size: 14px;">
                        Place your bet and cash out before the crash to win!
                    </div>
                </div>
            </div>
            
            <div class="bets-container">
                <div class="bankroll-info">
                    <div class="bankroll-title">Bankroll Stats</div>
                    <div class="bankroll-stats">
                        <div class="stat-item">
                            <span class="stat-label">Total Bankroll</span>
                            <span class="stat-value" id="total-bankroll">0.00000000 BTC</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-label">Total Bets</span>
                            <span class="stat-value" id="total-bets">0</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-label">Total Bet Amount</span>
                            <span class="stat-value" id="total-bet-amount">0.00000000 BTC</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-label">Active Players</span>
                            <span class="stat-value" id="active-players">0</span>
                        </div>
                    </div>
                </div>
                
                <div class="bets-header">Active Bets</div>
                <div class="bets-list" id="betsList">
                    <div style="text-align: center; color: #8b949e; padding: 20px;">No active bets yet</div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let currentGameId = null;
        let currentBetId = null;
        let currentMultiplier = 1.0;
        let gameUpdateInterval = null;
        
        // Get user balance
        async function getBalance() {
            try {
                const response = await fetch('/api/user/balance/');
                const data = await response.json();
                if (data.balance !== undefined) {
                    document.getElementById('user-balance').textContent = data.balance.toFixed(8);
                }
            } catch (error) {
                console.error('Error getting balance:', error);
            }
        }
        
        // Get game state and update multiplier
        async function updateGameState() {
            try {
                const response = await fetch('/api/game/state/');
                const data = await response.json();
                
                console.log('Game state:', data);
                
                if (data.status === 'active') {
                    currentGameId = data.game_id;
                    currentMultiplier = data.current_multplier || 1.0;
                    console.log('Current multiplier:', currentMultiplier);
                    updateMultiplier(currentMultiplier);
                    updateBankrollStats(data);
                    updateBetsList(data.bets);
                } else {
                    // Game ended, wait for new one
                    console.log('Game ended, waiting for new game...');
                    setTimeout(updateGameState, 3000);
                }
            } catch (error) {
                console.error('Error getting game state:', error);
                setTimeout(updateGameState, 3000);
            }
        }
        
        // Get bets
        async function getBets() {
            try {
                const response = await fetch('/api/game/bets/');
                const data = await response.json();
                if (!data.error) {
                    updateBetsList(data.bets);
                    updateBankrollStats(data);
                }
            } catch (error) {
                console.error('Error getting bets:', error);
            }
        }
        
        // Update bankroll stats
        function updateBankrollStats(data) {
            if (data.total_bankroll !== undefined) {
                document.getElementById('total-bankroll').textContent = data.total_bankroll.toFixed(8) + ' BTC';
            }
            if (data.total_bets !== undefined) {
                document.getElementById('total-bets').textContent = data.total_bets;
            }
            if (data.total_bet_amount !== undefined) {
                document.getElementById('total-bet-amount').textContent = data.total_bet_amount.toFixed(8) + ' BTC';
            }
            if (data.bets) {
                document.getElementById('active-players').textContent = new Set(data.bets.map(bet => bet.username)).size;
            }
        }
        
        // Update bets list
        function updateBetsList(bets) {
            const betsList = document.getElementById('betsList');
            betsList.innerHTML = '';
            
            if (!bets || bets.length === 0) {
                betsList.innerHTML = '<div style="text-align: center; color: #8b949e; padding: 20px;">No active bets yet</div>';
                return;
            }
            
            bets.forEach(bet => {
                const betItem = document.createElement('div');
                betItem.className = 'bet-item';
                
                let statusHtml = '';
                if (bet.cash_out_point) {
                    statusHtml = `<span class="bet-cashout">Cashed out @ ${bet.cash_out_point.toFixed(2)}x</span>`;
                } else {
                    statusHtml = '<span class="bet-pending">In play...</span>';
                }
                
                betItem.innerHTML = `
                    <div>
                        <span class="bet-username">${bet.username}</span>
                        <span class="bet-amount">${bet.amount.toFixed(8)} BTC</span>
                    </div>
                    <div>
                        ${statusHtml}
                    </div>
                `;
                betsList.appendChild(betItem);
            });
        }
        
        // Update multiplier display
        function updateMultiplier(multiplier) {
            currentMultiplier = multiplier;
            const multiplierElement = document.getElementById('multiplier');
            multiplierElement.textContent = multiplier.toFixed(2) + 'x';
            
            if (multiplier > 5) {
                multiplierElement.style.color = '#3fb950';
            } else if (multiplier > 2) {
                multiplierElement.style.color = '#ffd33d';
            } else {
                multiplierElement.style.color = '#f85149';
            }
        }
        
        // Place bet
        document.getElementById('placeBet').addEventListener('click', async () => {
            const amount = parseFloat(document.getElementById('betAmount').value);
            
            if (amount <= 0) {
                alert('Please enter a valid bet amount');
                return;
            }
            
            try {
                const response = await fetch('/api/game/bet/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken')
                    },
                    body: JSON.stringify({ amount: amount })
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    currentBetId = data.bet_id;
                    document.getElementById('cashOut').disabled = false;
                    document.getElementById('placeBet').disabled = true;
                    document.getElementById('user-balance').textContent = data.new_balance.toFixed(8);
                    getBets();
                } else {
                    alert('Error: ' + data.error);
                }
            } catch (error) {
                console.error('Error placing bet:', error);
            }
        });
        
        // Cash out
        document.getElementById('cashOut').addEventListener('click', async () => {
            try {
                const response = await fetch('/api/game/cashout/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken')
                    },
                    body: JSON.stringify({ 
                        bet_id: currentBetId,
                        current_multiplier: currentMultiplier
                    })
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    alert('Cashed out! Profit: ' + data.profit.toFixed(8) + ' BTC');
                    document.getElementById('cashOut').disabled = true;
                    document.getElementById('placeBet').disabled = false;
                    document.getElementById('user-balance').textContent = data.new_balance.toFixed(8);
                    currentBetId = null;
                    getBets();
                } else {
                    alert('Error: ' + data.error);
                }
            } catch (error) {
                console.error('Error cashing out:', error);
            }
        });
        
        // Helper function to get CSRF token
        function getCookie(name) {
            let cookieValue = null;
            if (document.cookie && document.cookie !== '') {
                const cookies = document.cookie.split(';');
                for (let i = 0; i < cookies.length; i++) {
                    const cookie = cookies[i].trim();
                    if (cookie.substring(0, name.length + 1) === (name + '=')) {
                        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                        break;
                    }
                }
            }
            return cookieValue;
        }
        
        // Initialize
        document.addEventListener('DOMContentLoaded', function() {
            console.log('Page loaded, initializing game...');
            getBalance();
            updateGameState();
            getBets();
            
            // Update game state every second
            gameUpdateInterval = setInterval(updateGameState, 1000);
            // Refresh bets every 5 seconds
            setInterval(getBets, 5000);
        });
    </script>
</body>
</html>
""",

        'game/templates/game/register.html': """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Register - Crash Game</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #0d1117;
            color: #c9d1d9;
        }
        .navbar {
            background-color: #161b22;
            color: white;
            padding: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #30363d;
        }
        .navbar a {
            color: #58a6ff;
            text-decoration: none;
            margin: 0 10px;
        }
        .navbar a:hover {
            text-decoration: underline;
        }
        .container {
            max-width: 400px;
            margin: 50px auto;
            padding: 20px;
        }
        .auth-container {
            background: #161b22;
            padding: 30px;
            border-radius: 8px;
            border: 1px solid #30363d;
        }
        .auth-container h2 {
            text-align: center;
            margin-bottom: 20px;
            color: #58a6ff;
        }
        .auth-container form p {
            display: flex;
            flex-direction: column;
            margin-bottom: 15px;
        }
        .auth-container label {
            margin-bottom: 5px;
            font-weight: bold;
            color: #f0f6fc;
        }
        .auth-container input {
            padding: 12px;
            border: 1px solid #30363d;
            border-radius: 6px;
            background-color: #0d1117;
            color: #c9d1d9;
            font-size: 16px;
        }
        .auth-container input:focus {
            outline: none;
            border-color: #58a6ff;
        }
        .auth-container button {
            width: 100%;
            padding: 12px;
            background-color: #238636;
            color: white;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            font-size: 16px;
            font-weight: bold;
        }
        .auth-container button:hover {
            background-color: #2ea043;
        }
        .auth-container p:last-child {
            text-align: center;
            margin-top: 20px;
            color: #8b949e;
        }
        .auth-container a {
            color: #58a6ff;
            text-decoration: none;
        }
        .auth-container a:hover {
            text-decoration: underline;
        }
        .errorlist {
            color: #f85149;
            margin: 5px 0;
            padding: 0;
            list-style: none;
        }
    </style>
</head>
<body>
    <div class="navbar">
        <div>
            <a href="/">Crash Game</a>
        </div>
        <div>
            <a href="/login">Login</a>
            <a href="/register">Register</a>
        </div>
    </div>

    <div class="container">
        <div class="auth-container">
            <h2>Create Account</h2>
            <form method="post">
                {% csrf_token %}
                {{ form.as_p }}
                <button type="submit">Register</button>
            </form>
            <p>Already have an account? <a href="/login">Login here</a></p>
        </div>
    </div>
</body>
</html>
""",

        'game/templates/game/login.html': """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login - Crash Game</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #0d1117;
            color: #c9d1d9;
        }
        .navbar {
            background-color: #161b22;
            color: white;
            padding: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #30363d;
        }
        .navbar a {
            color: #58a6ff;
            text-decoration: none;
            margin: 0 10px;
        }
        .navbar a:hover {
            text-decoration: underline;
        }
        .container {
            max-width: 400px;
            margin: 50px auto;
            padding: 20px;
        }
        .auth-container {
            background: #161b22;
            padding: 30px;
            border-radius: 8px;
            border: 1px solid #30363d;
        }
        .auth-container h2 {
            text-align: center;
            margin-bottom: 20px;
            color: #58a6ff;
        }
        .auth-container form p {
            display: flex;
            flex-direction: column;
            margin-bottom: 15px;
        }
        .auth-container label {
            margin-bottom: 5px;
            font-weight: bold;
            color: #f0f6fc;
        }
        .auth-container input {
            padding: 12px;
            border: 1px solid #30363d;
            border-radius: 6px;
            background-color: #0d1117;
            color: #c9d1d9;
            font-size: 16px;
        }
        .auth-container input:focus {
            outline: none;
            border-color: #58a6ff;
        }
        .auth-container button {
            width: 100%;
            padding: 12px;
            background-color: #238636;
            color: white;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            font-size: 16px;
            font-weight: bold;
        }
        .auth-container button:hover {
            background-color: #2ea043;
        }
        .auth-container p:last-child {
            text-align: center;
            margin-top: 20px;
            color: #8b949e;
        }
        .auth-container a {
            color: #58a6ff;
            text-decoration: none;
        }
        .auth-container a:hover {
            text-decoration: underline;
        }
        .errorlist {
            color: #f85149;
            margin: 5px 0;
            padding: 0;
            list-style: none;
        }
    </style>
</head>
<body>
    <div class="navbar">
        <div>
            <a href="/">Crash Game</a>
        </div>
        <div>
            <a href="/login">Login</a>
            <a href="/register">Register</a>
        </div>
    </div>

    <div class="container">
        <div class="auth-container">
            <h2>Login</h2>
            <form method="post">
                {% csrf_token %}
                <p>
                    <label for="id_username">Username:</label>
                    <input type="text" name="username" id="id_username" required>
                </p>
                <p>
                    <label for="id_password">Password:</label>
                    <input type="password" name="password" id="id_password" required>
                </p>
                <button type="submit">Login</button>
            </form>
            <p>Don't have an account? <a href="/register">Register here</a></p>
        </div>
    </div>
</body>
</html>
""",

        'manage.py': """#!/usr/bin/env python
import os
import sys

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'crash_game.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)
""",

        'README.md': """# Django Crash Game

A Bustabit-like crash game built with Django.

## Features

- Real-time multiplier updates
- Place bets and cash out functionality
- User registration and authentication
- Balance management
- Bustabit-style interface with bet list and bankroll stats
- Responsive web interface

## Installation

1. Extract the ZIP file
2. Create a virtual environment: `python -m venv venv`
3. Activate the virtual environment:
   - Windows: `venv\\Scripts\\activate`
   - Linux/Mac: `source venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Run migrations: `python manage.py migrate`
6. Create a superuser: `python manage.py createsuperuser`
7. Run the development server: `python manage.py runserver`

## Usage

1. Open your browser and go to `http://localhost:8000`
2. Register a new account or login
3. Place bets and try to cash out before the crash
4. View real-time bet list and bankroll statistics

## Admin Interface

Access the admin interface at `http://localhost:8000/admin` to manage games, players, and bets.
"""
    }

    # Create the project directory structure
    os.makedirs('django_crash_game/crash_game', exist_ok=True)
    os.makedirs('django_crash_game/game', exist_ok=True)
    os.makedirs('django_crash_game/game/templates/game', exist_ok=True)

    # Create all files
    for file_path, content in project_structure.items():
        full_path = os.path.join('django_crash_game', file_path)
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)

    # Create a ZIP file of the project
    with zipfile.ZipFile('django_crash_game.zip', 'w') as zipf:
        for root, dirs, files in os.walk('django_crash_game'):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, 'django_crash_game')
                zipf.write(file_path, arcname)

    # Clean up the temporary directory
    import shutil
    shutil.rmtree('django_crash_game')

    print("Django Crash Game project created successfully!")
    print("ZIP file: django_crash_game.zip")
    print("\nTo set up the project:")
    print("1. Extract the ZIP file")
    print("2. Navigate to the project directory")
    print("3. Run: pip install -r requirements.txt")
    print("4. Run: python manage.py migrate")
    print("5. Run: python manage.py createsuperuser")
    print("6. Run: python manage.py runserver")
    print("7. Open http://localhost:8000 in your browser")
    print("\nImportant: Check the browser console (F12) for any JavaScript errors if the multiplier doesn't update.")

if __name__ == '__main__':
    create_django_crash_game()