import telebot
from telebot import types
import random
import time
import json
import os

# Токен бота
TOKEN = '8019174987:AAFd_qG434htnd94mnCOZfd2ejD0hgTGUJk'
bot = telebot.TeleBot(TOKEN)

# Владелец и канал
OWNER_USERNAME = '@kyniks'
CHANNEL_USERNAME = '@werdoxz_wiinere'

# Файл для хранения данных
DATA_FILE = 'bot_data.json'

# Данные пользователей: {user_id: {'balance': int, 'game': {...}, 'referrals': int, 'referrer': int}}
users = {}

# Коэффициенты для башни (уровень -> множитель)
TOWER_MULTIPLIERS = {
    1: 1.3,
    2: 2.1,
    3: 3.7,
    4: 4.55,
    5: 5.4,
    6: 6.21,
    7: 8.3
}

# Загрузка данных из файла
def load_data():
    global users
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            users = json.load(f)
            # Конвертируем ключи обратно в int
            users = {int(k): v for k, v in users.items()}

# Сохранение данных в файл
def save_data():
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

# Инициализация пользователя
def get_user(user_id):
    if str(user_id) not in users:
        users[str(user_id)] = {'balance': 1000, 'game': None, 'referrals': 0, 'referrer': None}
        save_data()
    return users[str(user_id)]

# Клавиатура главного меню
def main_menu_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton('🏰 Башня'),
        types.KeyboardButton('⚫️⚪️ Фишки'),
        types.KeyboardButton('🏀 Мячик'),
        types.KeyboardButton('🎲 X2/X3/X5'),
        types.KeyboardButton('🔫 Русская рулетка'),
        types.KeyboardButton('💰 Баланс'),
        types.KeyboardButton('👥 Рефералы'),
        types.KeyboardButton('🏆 Топ'),
        types.KeyboardButton('❓ Помощь')
    )
    return markup

# Команда /start
@bot.message_handler(commands=['start'])
def start_message(message):
    user_id = message.from_user.id
    args = message.text.split()
    
    # Реферальная система
    if len(args) > 1 and args[1].isdigit():
        referrer_id = args[1]
        if str(referrer_id) != str(user_id):  # Нельзя пригласить самого себя
            user = get_user(user_id)
            if user['referrer'] is None:
                user['referrer'] = referrer_id
                # Начисляем бонус пригласившему
                if str(referrer_id) in users:
                    users[str(referrer_id)]['balance'] += 3000
                    users[str(referrer_id)]['referrals'] += 1
                    try:
                        bot.send_message(int(referrer_id), f"🎉 По твоей реферальной ссылке зарегистрировался новый пользователь! +3000 кредитов!")
                    except:
                        pass
                save_data()
    
    get_user(user_id)
    bot.send_message(
        user_id,
        f"👋 Добро пожаловать в игрового бота!\n\n"
        f"Владелец: {OWNER_USERNAME}\n"
        f"Канал: {CHANNEL_USERNAME}\n\n"
        f"Твой текущий баланс: {users[str(user_id)]['balance']} кредитов.\n"
        f"Выбери игру в меню ниже.",
        reply_markup=main_menu_keyboard()
    )

# Команда /balance
@bot.message_handler(commands=['balance'])
def balance_command(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    bot.send_message(user_id, f"💰 Твой баланс: {user['balance']} кредитов.")

# Команда /give (передача валюты)
@bot.message_handler(commands=['give'])
def give_money(message):
    user_id = message.from_user.id
    try:
        parts = message.text.split()
        if len(parts) != 3:
            bot.send_message(user_id, "❌ Использование: /give @username сумма")
            return
        
        target_username = parts[1].replace('@', '')
        amount = int(parts[2])
        
        if amount <= 0:
            bot.send_message(user_id, "❌ Сумма должна быть положительной.")
            return
        
        # Поиск пользователя по username
        target_user = None
        for uid, data in users.items():
            try:
                chat = bot.get_chat(int(uid))
                if chat.username and chat.username.lower() == target_username.lower():
                    target_user = int(uid)
                    break
            except:
                continue
        
        if not target_user:
            bot.send_message(user_id, "❌ Пользователь не найден или не начинал диалог с ботом.")
            return
        
        user = get_user(user_id)
        if user['balance'] < amount:
            bot.send_message(user_id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}")
            return
        
        # Переводим средства
        user['balance'] -= amount
        users[str(target_user)]['balance'] += amount
        save_data()
        
        bot.send_message(user_id, f"✅ Ты перевёл {amount} кредитов пользователю @{target_username}")
        bot.send_message(target_user, f"💰 Тебе перевели {amount} кредитов от @{message.from_user.username}")
        
    except ValueError:
        bot.send_message(user_id, "❌ Сумма должна быть числом.")
    except Exception as e:
        bot.send_message(user_id, f"❌ Ошибка: {e}")

# Команда /top
@bot.message_handler(commands=['top'])
def top_command(message):
    show_top(message.chat.id)

def show_top(chat_id):
    # Сортируем пользователей по балансу
    sorted_users = sorted(users.items(), key=lambda x: x[1]['balance'], reverse=True)[:10]
    
    if not sorted_users:
        bot.send_message(chat_id, "Пока нет пользователей в топе.")
        return
    
    text = "🏆 ТОП 10 ПО БАЛАНСУ:\n\n"
    for i, (uid, data) in enumerate(sorted_users, 1):
        try:
            user = bot.get_chat(int(uid))
            name = user.first_name
            if user.username:
                name = f"@{user.username}"
        except:
            name = f"ID {uid}"
        
        text += f"{i}. {name} — {data['balance']} кредитов\n"
    
    bot.send_message(chat_id, text)

# Обработка текстовых сообщений (меню)
@bot.message_handler(content_types=['text'])
def handle_text(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    text = message.text

    if text == '💰 Баланс':
        bot.send_message(user_id, f"💰 Твой баланс: {user['balance']} кредитов.")
    
    elif text == '👥 Рефералы':
        ref_link = f"https://t.me/{bot.get_me().username}?start={user_id}"
        text = f"👥 Твоя реферальная ссылка:\n{ref_link}\n\n"
        text += f"Приглашено друзей: {user['referrals']}\n"
        text += "За каждого друга ты получаешь +3000 кредитов!"
        bot.send_message(user_id, text)
    
    elif text == '🏆 Топ':
        show_top(user_id)
    
    elif text == '❓ Помощь':
        help_text = (
            "🕹 Доступные игры:\n\n"
            "🏰 Башня: выбираешь количество мин (1-4) и открываешь ячейки. "
            "За каждую безопасную ячейку множитель растёт. Можно остановиться и забрать выигрыш.\n\n"
            "⚫️⚪️ Фишки: угадай цвет. Шанс 50%, коэффициент x2.\n\n"
            "🏀 Мячик: кинь мяч. Попадание — x2.2, промах — проигрыш.\n\n"
            "🎲 X2/X3/X5: выбери множитель и испытай удачу!\n"
            "x2 — шанс 40%, x3 — 45%, x5 — 15%\n\n"
            "🔫 Русская рулетка: рискни! Шанс выжить 5/6, множитель x2.135\n\n"
            "💰 Баланс — проверить счёт\n"
            "👥 Рефералы — получить ссылку для приглашения друзей\n"
            "🏆 Топ — лучшие игроки\n\n"
            "💸 Перевод валюты: /give @username сумма\n\n"
            f"Владелец: {OWNER_USERNAME}\nКанал: {CHANNEL_USERNAME}"
        )
        bot.send_message(user_id, help_text)
    
    elif text == '🏰 Башня':
        if user['game'] is not None:
            bot.send_message(user_id, "❌ Сначала заверши текущую игру.")
            return
        bot.send_message(user_id, "Введите сумму ставки (целое число):")
        user['game'] = {'type': 'tower', 'stage': 'waiting_bet'}
        save_data()
    
    elif text == '⚫️⚪️ Фишки':
        if user['game'] is not None:
            bot.send_message(user_id, "❌ Сначала заверши текущую игру.")
            return
        bot.send_message(user_id, "Введите сумму ставки:")
        user['game'] = {'type': 'color', 'stage': 'waiting_bet'}
        save_data()
    
    elif text == '🏀 Мячик':
        if user['game'] is not None:
            bot.send_message(user_id, "❌ Сначала заверши текущую игру.")
            return
        bot.send_message(user_id, "Введите сумму ставки:")
        user['game'] = {'type': 'ball', 'stage': 'waiting_bet'}
        save_data()
    
    elif text == '🎲 X2/X3/X5':
        if user['game'] is not None:
            bot.send_message(user_id, "❌ Сначала заверши текущую игру.")
            return
        bot.send_message(user_id, "Введите сумму ставки:")
        user['game'] = {'type': 'random_x', 'stage': 'waiting_bet'}
        save_data()
    
    elif text == '🔫 Русская рулетка':
        if user['game'] is not None:
            bot.send_message(user_id, "❌ Сначала заверши текущую игру.")
            return
        bot.send_message(user_id, "Введите сумму ставки:")
        user['game'] = {'type': 'russian_roulette', 'stage': 'waiting_bet'}
        save_data()
    
    else:
        # Проверяем, не ожидаем ли мы ставку
        if user.get('game') and user['game'].get('stage') == 'waiting_bet':
            try:
                bet = int(text)
                if bet <= 0:
                    bot.send_message(user_id, "❌ Ставка должна быть положительной.")
                    return
                if bet > user['balance']:
                    bot.send_message(user_id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
                    return
                
                user['balance'] -= bet
                user['game']['bet'] = bet
                game_type = user['game']['type']
                
                if game_type == 'tower':
                    markup = types.InlineKeyboardMarkup(row_width=2)
                    for i in range(1, 5):
                        markup.add(types.InlineKeyboardButton(f"{i} мина(ы)", callback_data=f"tower_mines_{i}"))
                    bot.send_message(user_id, f"Ставка принята: {bet} кредитов.\nВыбери количество мин:", reply_markup=markup)
                    user['game']['stage'] = 'choosing_mines'
                
                elif game_type == 'color':
                    markup = types.InlineKeyboardMarkup(row_width=2)
                    markup.add(
                        types.InlineKeyboardButton("⚫️ Чёрное", callback_data="color_black"),
                        types.InlineKeyboardButton("⚪️ Белое", callback_data="color_white")
                    )
                    bot.send_message(user_id, f"Ставка: {bet} кредитов.\nВыбери цвет:", reply_markup=markup)
                    user['game']['stage'] = 'playing'
                
                elif game_type == 'ball':
                    markup = types.InlineKeyboardMarkup()
                    markup.add(types.InlineKeyboardButton("🏀 Кинуть мяч", callback_data="ball_throw"))
                    bot.send_message(user_id, f"Ставка: {bet} кредитов.\nНажми, чтобы кинуть мяч:", reply_markup=markup)
                    user['game']['stage'] = 'playing'
                
                elif game_type == 'random_x':
                    markup = types.InlineKeyboardMarkup(row_width=3)
                    markup.add(
                        types.InlineKeyboardButton("x2 (40%)", callback_data="random_x2"),
                        types.InlineKeyboardButton("x3 (45%)", callback_data="random_x3"),
                        types.InlineKeyboardButton("x5 (15%)", callback_data="random_x5")
                    )
                    bot.send_message(user_id, f"Ставка: {bet} кредитов.\nВыбери множитель:", reply_markup=markup)
                    user['game']['stage'] = 'playing'
                
                elif game_type == 'russian_roulette':
                    markup = types.InlineKeyboardMarkup()
                    markup.add(types.InlineKeyboardButton("🔫 Крутить барабан и стрелять", callback_data="roulette_shoot"))
                    bot.send_message(user_id, f"Ставка: {bet} кредитов.\nГотов рискнуть?", reply_markup=markup)
                    user['game']['stage'] = 'playing'
                
                save_data()
                
            except ValueError:
                bot.send_message(user_id, "❌ Введи число.")
        else:
            bot.send_message(user_id, "Я тебя не понимаю. Используй меню.")

# Обработка inline-кнопок
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    user = get_user(user_id)

    if not user.get('game'):
        bot.answer_callback_query(call.id, "Игра не активна. Начни новую.")
        return

    game = user['game']
    data = call.data

    # Башня: выбор количества мин
    if data.startswith('tower_mines_'):
        if game['type'] != 'tower' or game['stage'] != 'choosing_mines':
            bot.answer_callback_query(call.id, "Ошибка состояния игры.")
            return
        mines = int(data.split('_')[2])
        if mines < 1 or mines > 4:
            bot.answer_callback_query(call.id, "Некорректное количество мин.")
            return
        # Генерируем поле
        cells = list(range(1, 8))
        random.shuffle(cells)
        mine_positions = set(cells[:mines])
        safe_positions = set(cells[mines:])
        game['mines'] = list(mine_positions)
        game['safe'] = list(safe_positions)
        game['opened'] = []
        game['steps'] = 0
        game['stage'] = 'playing_tower'
        save_data()
        show_tower_field(user_id, game)
        bot.answer_callback_query(call.id)

    # Башня: открытие ячейки
    elif data.startswith('tower_cell_'):
        if game['type'] != 'tower' or game['stage'] != 'playing_tower':
            bot.answer_callback_query(call.id, "Игра неактивна.")
            return
        cell = int(data.split('_')[2])
        if cell in game['opened']:
            bot.answer_callback_query(call.id, "Ячейка уже открыта.")
            return
        if cell in game['mines']:
            bot.edit_message_text(
                f"💥 Ты открыл мину! Ты проиграл {game['bet']} кредитов.\nБаланс: {user['balance']}",
                user_id,
                call.message.message_id
            )
            user['game'] = None
            save_data()
            bot.answer_callback_query(call.id, "Ты проиграл!")
        else:
            game['opened'].append(cell)
            game['steps'] += 1
            current_mult = TOWER_MULTIPLIERS[game['steps']]
            current_win = int(game['bet'] * current_mult)

            if len(game['opened']) == len(game['safe']):
                user['balance'] += current_win
                bot.edit_message_text(
                    f"🎉 Ты открыл все безопасные ячейки!\nТвой выигрыш: {current_win} кредитов (x{current_mult})\nНовый баланс: {user['balance']}",
                    user_id,
                    call.message.message_id
                )
                user['game'] = None
                save_data()
                bot.answer_callback_query(call.id, "Ты выиграл!")
            else:
                markup = types.InlineKeyboardMarkup(row_width=2)
                markup.add(
                    types.InlineKeyboardButton("✅ Забрать", callback_data="tower_take"),
                    types.InlineKeyboardButton("🔄 Продолжить", callback_data="tower_continue")
                )
                bot.edit_message_text(
                    f"✅ Ячейка {cell} безопасна!\nТы открыл {game['steps']} ячеек.\n"
                    f"Текущий множитель: x{current_mult}\n"
                    f"Если остановишься, получишь {current_win} кредитов.",
                    user_id,
                    call.message.message_id,
                    reply_markup=markup
                )
                save_data()
                bot.answer_callback_query(call.id)

    # Башня: забрать выигрыш
    elif data == 'tower_take':
        if game['type'] != 'tower' or game['stage'] != 'playing_tower':
            bot.answer_callback_query(call.id, "Ошибка.")
            return
        steps = game['steps']
        if steps == 0:
            bot.answer_callback_query(call.id, "Ты ещё не открыл ни одной ячейки.")
            return
        current_mult = TOWER_MULTIPLIERS[steps]
        win = int(game['bet'] * current_mult)
        user['balance'] += win
        bot.edit_message_text(
            f"✅ Ты забрал выигрыш: {win} кредитов (x{current_mult})\nНовый баланс: {user['balance']}",
            user_id,
            call.message.message_id
        )
        user['game'] = None
        save_data()
        bot.answer_callback_query(call.id)

    # Башня: продолжить
    elif data == 'tower_continue':
        if game['type'] != 'tower' or game['stage'] != 'playing_tower':
            bot.answer_callback_query(call.id, "Ошибка.")
            return
        bot.delete_message(user_id, call.message.message_id)
        show_tower_field(user_id, game)
        bot.answer_callback_query(call.id)

    # Игра цвет
    elif data.startswith('color_'):
        if game['type'] != 'color' or game['stage'] != 'playing':
            bot.answer_callback_query(call.id, "Игра неактивна.")
            return
        bet = game['bet']
        choice = data.split('_')[1]
        result = random.choice(['black', 'white'])
        if choice == result:
            win = bet * 2
            user['balance'] += win
            bot.edit_message_text(
                f"🎉 Выпало {'⚫️ чёрное' if result == 'black' else '⚪️ белое'}! Ты угадал!\n"
                f"Ты выиграл {win} кредитов!\nНовый баланс: {user['balance']}",
                user_id,
                call.message.message_id
            )
        else:
            bot.edit_message_text(
                f"❌ Выпало {'⚫️ чёрное' if result == 'black' else '⚪️ белое'}. Ты проиграл {bet} кредитов.\n"
                f"Баланс: {user['balance']}",
                user_id,
                call.message.message_id
            )
        user['game'] = None
        save_data()
        bot.answer_callback_query(call.id)

    # Игра мячик
    elif data == 'ball_throw':
        if game['type'] != 'ball' or game['stage'] != 'playing':
            bot.answer_callback_query(call.id, "Игра неактивна.")
            return
        bet = game['bet']
        if random.random() < 0.5:
            win = int(bet * 2.2)
            user['balance'] += win
            bot.edit_message_text(
                f"🏀 Мяч попал! Ты выиграл {win} кредитов (x2.2)!\nНовый баланс: {user['balance']}",
                user_id,
                call.message.message_id
            )
        else:
            bot.edit_message_text(
                f"❌ Мяч не попал. Ты проиграл {bet} кредитов.\nБаланс: {user['balance']}",
                user_id,
                call.message.message_id
            )
        user['game'] = None
        save_data()
        bot.answer_callback_query(call.id)

    # Игра X2/X3/X5
    elif data.startswith('random_x'):
        if game['type'] != 'random_x' or game['stage'] != 'playing':
            bot.answer_callback_query(call.id, "Игра неактивна.")
            return
        
        bet = game['bet']
        chosen = data.split('_')[1]  # x2, x3, x5
        
        # Шансы
        if chosen == 'x2':
            win_mult = 2
            chance = 40
        elif chosen == 'x3':
            win_mult = 3
            chance = 45
        else:  # x5
            win_mult = 5
            chance = 15
        
        # Розыгрыш
        if random.randint(1, 100) <= chance:
            win = bet * win_mult
            user['balance'] += win
            result_text = f"🎉 Удача! x{win_mult} сработало!\nТы выиграл {win} кредитов!"
        else:
            result_text = f"❌ Не повезло. Ты проиграл {bet} кредитов."
        
        bot.edit_message_text(
            f"{result_text}\nНовый баланс: {user['balance']}",
            user_id,
            call.message.message_id
        )
        user['game'] = None
        save_data()
        bot.answer_callback_query(call.id)

    # Русская рулетка
    elif data == 'roulette_shoot':
        if game['type'] != 'russian_roulette' or game['stage'] != 'playing':
            bot.answer_callback_query(call.id, "Игра неактивна.")
            return
        
        bet = game['bet']
        # 1 патрон из 6
        if random.randint(1, 6) == 1:
            # Проигрыш
            bot.edit_message_text(
                f"💥 Бах! Тебе не повезло...\nТы проиграл {bet} кредитов.\nБаланс: {user['balance']}",
                user_id,
                call.message.message_id
            )
        else:
            # Выигрыш (x2.135)
            win = int(bet * 2.135)
            user['balance'] += win
            bot.edit_message_text(
                f"😌 Щелчок... Ты выжил!\nТы выиграл {win} кредитов (x2.135)!\nНовый баланс: {user['balance']}",
                user_id,
                call.message.message_id
            )
        
        user['game'] = None
        save_data()
        bot.answer_callback_query(call.id)

def show_tower_field(user_id, game):
    """Отображает поле башни с неоткрытыми ячейками"""
    markup = types.InlineKeyboardMarkup(row_width=4)
    buttons = []
    for cell in range(1, 8):
        if cell not in game['opened']:
            buttons.append(types.InlineKeyboardButton(f"📦 {cell}", callback_data=f"tower_cell_{cell}"))
    markup.add(*buttons)
    bot.send_message(user_id, "Выбери ячейку, чтобы открыть:", reply_markup=markup)

# Загрузка данных при старте
load_data()

# Запуск бота
if __name__ == '__main__':
    print("Бот запущен...")
    bot.infinity_polling()