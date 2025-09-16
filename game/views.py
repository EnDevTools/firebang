from django.shortcuts import render, redirect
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
