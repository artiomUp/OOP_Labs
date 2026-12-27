from menu import MenuHandler


class Bot:
    def __init__(self, token, repository, schedule):
        import telebot
        from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
        self.client = telebot.TeleBot(token, threaded=False)
        self.menu = MenuHandler(repository, schedule)
        self.markup_type = InlineKeyboardMarkup
        self.button_type = InlineKeyboardButton
        self.client.register_message_handler(self.receive, func=lambda m: True, content_types=['text', 'photo', 'sticker', 'voice', 'document'])
        self.client.register_callback_query_handler(self.receive_button, func=lambda c: True)

    def send(self, chat_id, screen):
        keyboard = self.markup_type()
        for row in screen.rows:
            keyboard.row(*(self.button_type(label, callback_data=data) for label, data in row))
        # Telegram ограничивает длину сообщения 4096 символами.
        chunks = []
        remaining = screen.text
        while len(remaining) > 3500:
            pos = remaining.rfind('\n', 0, 3500)
            pos = pos if pos > 0 else 3500
            chunks.append(remaining[:pos])
            remaining = remaining[pos:].lstrip('\n')
        chunks.append(remaining)
        for i, chunk in enumerate(chunks):
            self.client.send_message(chat_id, chunk, reply_markup=keyboard if i == len(chunks)-1 else None,
                                     disable_web_page_preview=True)

    def receive(self, message):
        # /start is only Telegram's built-in entry point; all actions use buttons.
        self.send(message.chat.id, self.menu.home(message.from_user.id))

    def receive_button(self, call):
        if call.message is None:
            self.client.answer_callback_query(call.id, 'Откройте чат с ботом.')
            return
        self.client.answer_callback_query(call.id)
        screen = self.menu.handle(call.from_user.id, call.data or '')
        self.send(call.message.chat.id, screen)

    def run(self):
        self.client.infinity_polling()
