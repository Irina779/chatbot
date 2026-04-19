#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import random
import re
import asyncio
import threading
import nltk
from flask import Flask
from sklearn.svm import LinearSVC
from sklearn.feature_extraction.text import TfidfVectorizer
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ============================================================
# 1. КОНФИГУРАЦИЯ БОТА (ваш существующий код)
# ============================================================

BOT_CONFIG = {
    'intents': {
        'hello': {
            'examples': ['Привет', 'Добрый день', 'Шалом', 'Здравствуй', 'Привет, бот'],
            'responses': ['Привет! Чем могу помочь?', 'Здравствуйте! У нас отличные цены на ремонт ПК.'],
            'theme_gen': 'greeting'
        },
        'bye': {
            'examples': ['Пока', 'До свидания', 'До скорой встречи', 'Всего хорошего'],
            'responses': ['До свидания! Если понадобится ремонт – обращайтесь.',
                          'Всего доброго! Не забудьте: диагностика бесплатно при заказе ремонта.'],
            'theme_gen': None
        },
        'name': {
            'examples': ['Как тебя зовут?', 'Твоё имя', 'Представься', 'Кто ты?'],
            'responses': ['Я бот-помощник сервиса "Компьютерный Доктор". Могу предложить ремонт и диагностику.'],
            'theme_gen': None
        },
        'repair_intro': {
            'examples': ['сломался компьютер', 'ноутбук не работает', 'нужен ремонт',
                         'чинить ПК', 'компьютер глючит', 'помогите с компьютером'],
            'responses': ['Расскажите подробнее, что случилось?',
                          'Опишите проблему: не включается, тормозит или шумит?'],
            'theme_gen': 'repair_diagnosis'
        },
        'symptoms_power': {
            'examples': ['не включается', 'нет питания', 'черный экран', 'не реагирует на кнопку', 'мертвый'],
            'responses': ['Похоже на проблему с блоком питания или материнской платой. '
                          'Мы проводим диагностику за 500 руб. При заказе ремонта стоимость диагностики вычитается. '
                          'Записать вас?'],
            'theme_app': ['repair_diagnosis'],
            'theme_gen': 'repair_offer'
        },
        'symptoms_slow': {
            'examples': ['тормозит', 'зависает', 'медленно работает', 'долго грузится', 'фризит'],
            'responses': ['Чаще всего нужна замена HDD на SSD или чистка системы. '
                          'У нас акция: установка SSD Samsung со скидкой 20%. Интересует?'],
            'theme_app': ['repair_diagnosis'],
            'theme_gen': 'repair_offer'
        },
        'symptoms_noise': {
            'examples': ['шумит', 'греется', 'вентилятор громко', 'перегрев', 'горячий'],
            'responses': ['Скорее всего, пора чистить систему охлаждения и менять термопасту. '
                          'У нас комплексная чистка с заменой термопасты всего за 1500 руб. Записаться?'],
            'theme_app': ['repair_diagnosis'],
            'theme_gen': 'repair_offer'
        },
        'want_order': {
            'examples': ['да', 'хочу', 'запишите', 'согласен', 'давай', 'интересно', 'сколько стоит'],
            'responses': ['Отлично! Оставьте ваш номер телефона (цифрами), и мастер перезвонит в течение часа.',
                          'Напишите ваш номер, и мы свяжемся с вами. Пример: 9123456789'],
            'theme_app': ['repair_offer'],
            'theme_gen': 'order_confirm'
        },
        'no_thanks': {
            'examples': ['нет', 'не надо', 'отказываюсь', 'потом', 'не нужно'],
            'responses': [
                'Хорошо. Если надумаете – обращайтесь. У нас также есть бесплатная консультация по телефону.'],
            'theme_app': ['repair_offer', 'greeting']
        },
        'phone_number': {
            'examples': ['89123456789', '1234567890', '89991234567', '79876543210'],
            'responses': ['Спасибо! Мастер свяжется с вами в ближайшее время. Приятного дня!'],
            'theme_app': ['order_confirm'],
            'theme_gen': None
        },
        'prices': {
            'examples': ['сколько стоит ремонт', 'цены', 'прайс', 'дорого', 'стоимость'],
            'responses': ['Диагностика – 500₽ (бесплатно при ремонте), замена SSD – от 2500₽ с работой, '
                          'чистка от пыли – 1500₽, ремонт материнской платы – от 3000₽.'],
            'theme_gen': None
        },
        'talk_weather': {
            'examples': ['какая погода', 'на улице дождь', 'сегодня солнечно', 'погода сегодня', 'холодно'],
            'responses': [
                'Погода сейчас отличная, но если у вас перегревается компьютер – мы можем помочь с чисткой системы.',
                'За окном прекрасно, а ваш ПК не тормозит? У нас акция на замену SSD!',
                'Погода может меняться, а качество наших услуг – нет. Нужен ремонт?'],
            'theme_gen': 'general_talk'
        },
        'talk_news': {
            'examples': ['что нового', 'новости', 'расскажи новости', 'что случилось в мире'],
            'responses': ['Новости сейчас разные, но главное – мы ремонтируем компьютеры! Хотите узнать цены?',
                          'В мире много событий, а у нас – скидка 20% на диагностику. Интересует?',
                          'Я больше разбираюсь в ремонте ПК, чем в новостях. Расскажите о проблеме с компьютером.'],
            'theme_gen': 'general_talk'
        },
        'talk_hobby': {
            'examples': ['чем занимаешься', 'твоё хобби', 'как дела', 'что ты умеешь', 'расскажи о себе'],
            'responses': ['Моё хобби – чинить компьютеры! У вас есть неисправности?',
                          'Я люблю помогать людям с ремонтом ПК. Кстати, сейчас у нас акция на чистку от пыли.',
                          'Моё призвание – диагностика и ремонт. Если ваш компьютер тормозит – обращайтесь!'],
            'theme_gen': 'general_talk'
        },
        'repair_reminder': {
            'examples': [],
            'responses': [
                'Кстати, если у вас есть проблемы с компьютером – мы всегда рядом. Диагностика всего 500₽.',
                'Напомню: мы делаем качественный ремонт ПК, замену SSD и чистку от пыли. Записаться?',
                'Пока мы болтаем, ваш компьютер может нуждаться в обслуживании. Хотите проверить его состояние?'
            ],
            'theme_gen': None
        }
    },
    'failure_phrases': [
        'Не понял. Давайте вернёмся к ремонту компьютеров?',
        'Переформулируйте, пожалуйста. Я помогаю с диагностикой и ремонтом ПК.',
        'Извините, я не обучен этому. Расскажите о неисправности вашего компьютера.'
    ]
}

# ============================================================
# 2. ОБУЧЕНИЕ ML-КЛАССИФИКАТОРА
# ============================================================

X_text = []
y = []
for intent, intent_data in BOT_CONFIG['intents'].items():
    for example in intent_data['examples']:
        X_text.append(example)
        y.append(intent)

vectorizer = TfidfVectorizer(analyzer='char', ngram_range=(3, 3))
X = vectorizer.fit_transform(X_text)
clf = LinearSVC(random_state=42, max_iter=3000)
clf.fit(X, y)

# ============================================================
# 3. ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================

HIST_THEME_LEN = 10
hist_theme = []
general_counter = 0
GENERAL_LIMIT = 2

def clear_phrase(phrase: str) -> str:
    phrase = phrase.lower()
    alphabet = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя- 0123456789'
    result = ''.join(ch for ch in phrase if ch in alphabet)
    return result.strip()

def is_phone_number(phrase: str) -> bool:
    cleaned = re.sub(r'\D', '', phrase)
    return len(cleaned) in (10, 11) and cleaned.isdigit()

def classify_intent_by_theme(replica: str, theme=None) -> str:
    replica_clean = clear_phrase(replica)
    for intent, intent_data in BOT_CONFIG['intents'].items():
        theme_app = intent_data.get('theme_app')
        if theme is None:
            if theme_app is not None:
                continue
        else:
            if theme_app is None:
                continue
            if not (theme in theme_app or '*' in theme_app):
                continue
        for example in intent_data['examples']:
            ex_clean = clear_phrase(example)
            if not ex_clean:
                continue
            distance = nltk.edit_distance(replica_clean, ex_clean)
            if distance / len(ex_clean) < 0.4:
                return intent
    return None

def classify_intent(replica: str) -> str:
    global hist_theme
    if is_phone_number(replica):
        return 'phone_number'
    for theme in hist_theme:
        intent = classify_intent_by_theme(replica, theme)
        if intent is not None:
            break
    else:
        intent = classify_intent_by_theme(replica, theme=None)
    if intent is not None:
        intent_data = BOT_CONFIG['intents'].get(intent, {})
        if 'theme_gen' in intent_data and intent_data['theme_gen']:
            new_theme = intent_data['theme_gen']
            if new_theme not in hist_theme:
                hist_theme.insert(0, new_theme)
                if len(hist_theme) > HIST_THEME_LEN:
                    hist_theme.pop()
    return intent

def get_answer_by_intent(intent: str) -> str:
    if intent in BOT_CONFIG['intents']:
        responses = BOT_CONFIG['intents'][intent].get('responses', [])
        if responses:
            return random.choice(responses)
    return None

def get_failure_phrase() -> str:
    return random.choice(BOT_CONFIG['failure_phrases'])

stats = {'intent': 0, 'failure': 0}

def bot(replica: str) -> str:
    global general_counter
    intent = classify_intent(replica)
    if intent in ('talk_weather', 'talk_news', 'talk_hobby'):
        general_counter += 1
        if general_counter >= GENERAL_LIMIT:
            general_counter = 0
            answer = get_answer_by_intent('repair_reminder')
            if answer:
                stats['intent'] += 1
                return answer
    else:
        general_counter = 0
    if intent:
        answer = get_answer_by_intent(intent)
        if answer:
            stats['intent'] += 1
            return answer
    stats['failure'] += 1
    return get_failure_phrase()

# ============================================================
# 4. TELEGRAM ОБРАБОТЧИКИ
# ============================================================

def get_main_keyboard():
    keyboard = [
        ['🖥️ Сломался компьютер', '💸 Цены'],
        ['📞 Записаться на ремонт', '❓ Помощь']
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Здравствуйте! Я бот "Компьютерный Доктор".\n'
        'Расскажите о проблеме или просто поговорите со мной.',
        reply_markup=get_main_keyboard()
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Я умею:\n'
        '- Диагностировать неисправности ПК\n'
        '- Предлагать ремонт (диагностика, замена SSD, чистка)\n'
        '- Записывать вас на ремонт\n'
        '- Поддерживать беседу на общие темы и плавно предлагать услуги\n'
        'Просто напишите, что случилось, или спросите о погоде/новостях.',
        reply_markup=get_main_keyboard()
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    if user_text == '🖥️ Сломался компьютер':
        user_text = 'сломался компьютер'
    elif user_text == '💸 Цены':
        user_text = 'цены'
    elif user_text == '📞 Записаться на ремонт':
        user_text = 'записаться'
    elif user_text == '❓ Помощь':
        await update.message.reply_text(
            'Просто опишите проблему словами.\n'
            'Например: "не включается", "тормозит", "шумит".\n'
            'Или поговорите со мной о погоде или новостях.',
            reply_markup=get_main_keyboard()
        )
        return
    answer = bot(user_text)
    await update.message.reply_text(answer, reply_markup=get_main_keyboard())

# ============================================================
# 5. ЗАПУСК ВЕБ-СЕРВЕРА И БОТА (исправленный)
# ============================================================

flask_app = Flask(__name__)

@flask_app.route('/')
@flask_app.route('/health')
def health():
    return "OK", 200

def run_bot():
    """Запуск бота в отдельном потоке с собственным циклом asyncio"""
    token = os.environ.get('TELEGRAM_TOKEN')
    if not token:
        print("Ошибка: переменная TELEGRAM_TOKEN не установлена")
        return
    # Создаём новый цикл событий для этого потока
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("Telegram-бот запущен и работает...")
    application.run_polling()

def run_flask():
    port = int(os.environ.get('PORT', 5000))
    flask_app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)

if __name__ == '__main__':
    # Запускаем Flask в основном потоке, а бота – в фоновом
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()
    run_flask()
