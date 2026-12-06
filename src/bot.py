from dotenv import load_dotenv
load_dotenv()

from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ConversationHandler, CallbackQueryHandler

from tg.commands import start, guide, indices_help, composites_help, class_help, vector_help
from tg.tg_constants import DATE, RADIUS, COMPOSITE
from tg.main_handlers import ask_radius, get_radius, get_date, get_file_data
from tg.composites_handlers import ask_composite, get_composite, composite_btn
from tg.indices_handlers import indices_btn
from tg.classification_handlers import classification_set_btn, classification_btn
from tg.vectorization_handlers import vectorization_btn

from core.config import token

import warnings
from telegram.warnings import PTBUserWarning

warnings.filterwarnings("ignore", message=".*per_message.*", category=PTBUserWarning)

application = (
    ApplicationBuilder()
    .token(token())
    .base_url("http://telegram-bot-api:8081/bot")
    .local_mode(True)
    .read_timeout(120)
    .write_timeout(120)
    .connect_timeout(30)
    .build()
)

conv_handler = ConversationHandler(
    entry_points=[MessageHandler(filters.TEXT & ~filters.COMMAND, ask_radius),
                  MessageHandler(filters.Document.ALL, get_file_data),
                  CallbackQueryHandler(ask_composite, pattern="custom:composite")],
    states={
        RADIUS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_radius), MessageHandler(filters.Document.ALL, get_file_data)],
        DATE:   [MessageHandler(filters.TEXT & ~filters.COMMAND, get_date), MessageHandler(filters.Document.ALL, get_file_data)],
        COMPOSITE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_composite)]
    },
    fallbacks=[
        CommandHandler("start", start),
    ],
)

application.add_handler(CommandHandler("start", start))
application.add_handler(CommandHandler("guide", guide))
application.add_handler(CommandHandler("indices", indices_help))
application.add_handler(CommandHandler("composites", composites_help))
application.add_handler(CommandHandler("class", class_help))
application.add_handler(CommandHandler("vector", vector_help))
application.add_handler(CallbackQueryHandler(indices_btn, pattern="i:"))
application.add_handler(CallbackQueryHandler(composite_btn, pattern="composite:"))
application.add_handler(CallbackQueryHandler(classification_btn, pattern="classification"))
application.add_handler(CallbackQueryHandler(classification_set_btn, pattern="class:"))
application.add_handler(CallbackQueryHandler(vectorization_btn, pattern="vectorization"))
application.add_handler(conv_handler)

application.run_polling()