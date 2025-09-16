#!/usr/bin/env python

import logging
import schedule
from threading import Thread
from time import sleep
import asyncio
import nest_asyncio

from telegram import (
    ReplyKeyboardRemove,
    Update,
)

from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    PollAnswerHandler,
    filters,
)

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
# set higher logging level for httpx to avoid all GET and POST requests being logged
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

application = Application.builder().token("").build()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Inform user about what this bot can do"""
    await update.message.reply_text(
        "Saunomisen ja avannon sopivan päivän äänestämiseksi valitse /poll."
    )


async def poll(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a predefined poll"""
    questions = ["Maanantai", "Tiistai", "Keskiviikko", "Torstai", "Perjantai", "En pääse :("]
    message = await context.bot.send_poll(
        update.effective_chat.id,
        "Seuraavan viikon saunan pollaus. Valitse sopivat päivät.",
        questions,
        is_anonymous=False,
        allows_multiple_answers=True,
    )
    # Save some info about the poll the bot_data for later use in receive_poll_answer
    payload = {
        message.poll.id: {
            "questions": questions,
            "message_id": message.message_id,
            "chat_id": update.effective_chat.id,
            "answers": 0,
        }
    }
    context.bot_data.update(payload)

def auto_poll_async_helper():
    loop = asyncio.new_event_loop()
    nest_asyncio.apply(loop)
    asyncio.set_event_loop(loop)
    loop.run_until_complete(auto_poll())


async def auto_poll() -> None:
    logger.info("tetst")
    """Sends a predefined poll"""
    questions = ["Maanantai", "Tiistai", "Keskiviikko", "Torstai", "Perjantai", "En pääse :("]
    message = await application.bot.send_poll(
        -4067506954,
        "Seuraavan viikon saunan pollaus. Valitse itselle sopivat päivät.",
        questions,
        is_anonymous=False,
        allows_multiple_answers=True,
    )
    # Save some info about the poll the bot_data for later use in receive_poll_answer
    payload = {
        message.poll.id: {  
            "questions": questions,
            "message_id": message.message_id,
            "chat_id": -4067506954,
            "answers": 0,
        }
    }
    application.bot_data.update(payload)



async def receive_poll_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Summarize a users poll vote"""
    answer = update.poll_answer
    answered_poll = context.bot_data[answer.poll_id]
    try:
        questions = answered_poll["questions"]
    # this means this poll answer update is from an old poll, we can't do our answering then
    except KeyError:
        return




async def receive_poll(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """On receiving polls, reply to it by a closed poll copying the received poll"""
    actual_poll = update.effective_message.poll
    # Only need to set the question and options, since all other parameters don't matter for
    # a closed poll
    await update.effective_message.reply_poll(
        question=actual_poll.question,
        options=[o.text for o in actual_poll.options],
        # with is_closed true, the poll/quiz is immediately closed
        is_closed=True,
        reply_markup=ReplyKeyboardRemove(),
    )




def schedule_checker():
    while True:
        schedule.run_pending()
        sleep(1)




def main() -> None:
    """Run bot."""
    # Create the Application and pass it your bot's token.
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("poll", poll))
    application.add_handler(MessageHandler(filters.POLL, receive_poll))
    application.add_handler(PollAnswerHandler(receive_poll_answer))

    # Schedule automatic poll sending to groupchat on every friday
    schedule.every().friday.at("20:00", "Europe/Amsterdam").do(auto_poll_async_helper)
    Thread(target=schedule_checker).start() 

    # Run the bot until the user presses Ctrl-C
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()