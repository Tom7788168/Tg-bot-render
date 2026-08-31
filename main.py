import os
import sys
import logging
import asyncio
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
import db

# 开启日志输出
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

# 从 Render 环境变量读取配置
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

if not BOT_TOKEN:
    logging.error("❌ 错误: 未能在环境变量中找到 BOT_TOKEN！")
    sys.exit(1)

def is_admin(user_id: int) -> bool:
    """验证是否为管理员"""
    if not ADMIN_ID:
        return True  # 若未设置 ADMIN_ID 则默认开放指令
    return str(user_id) == str(ADMIN_ID).strip()

# ==================== 管理员指令 ====================
async def cmd_add_word(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ 你没有管理员权限！")
        return
    if not context.args:
        await update.message.reply_text("💡 用法: `/add_word 违禁词`", parse_mode="Markdown")
        return
    word = context.args[0]
    if db.add_banned_word(word):
        await update.message.reply_text(f"✅ 已成功添加违禁词: `{word}`", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"⚠️ 违禁词 `{word}` 已存在！", parse_mode="Markdown")

async def cmd_del_word(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("💡 用法: `/del_word 违禁词`", parse_mode="Markdown")
        return
    word = context.args[0]
    if db.del_banned_word(word):
        await update.message.reply_text(f"🗑️ 已删除违禁词: `{word}`", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ 未找到违禁词: `{word}`", parse_mode="Markdown")

async def cmd_list_words(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    words = db.get_banned_words()
    if not words:
        await update.message.reply_text("📝 当前违禁词列表为空。")
    else:
        text = "🚫 **当前违禁词列表：**\n" + "\n".join([f"- `{w}`" for w in words])
        await update.message.reply_text(text, parse_mode="Markdown")

async def cmd_add_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if len(context.args) < 2:
        await update.message.reply_text("💡 用法: `/add_reply 关键字 回复内容`", parse_mode="Markdown")
        return
    keyword = context.args[0]
    reply_text = " ".join(context.args[1:])
    db.add_auto_reply(keyword, reply_text)
    await update.message.reply_text(f"✅ 已设置关键字回复：\n**关键字**: `{keyword}`\n**回复**: {reply_text}", parse_mode="Markdown")

async def cmd_del_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("💡 用法: `/del_reply 关键字`", parse_mode="Markdown")
        return
    keyword = context.args[0]
    if db.del_auto_reply(keyword):
        await update.message.reply_text(f"🗑️ 已删除关键字回复: `{keyword}`", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ 未找到关键字: `{keyword}`", parse_mode="Markdown")

# ==================== 消息监听 ====================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if not text:
        return

    # 1. 检查违禁词
    banned_words = db.get_banned_words()
    for word in banned_words:
        if word in text:
            try:
                await update.message.delete()
                warning = await update.message.chat.send_message(
                    f"⚠️ [{update.message.from_user.first_name}] 发送的内容包含违禁词，已自动删除。"
                )
                await asyncio.sleep(3)
                await warning.delete()
                return
            except Exception as e:
                logging.error(f"删帖失败: {e}")

    # 2. 匹配自动回复
    auto_replies = db.get_auto_replies()
    if text in auto_replies:
        await update.message.reply_text(auto_replies[text])

def main():
    db.init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    # 注册指令
    app.add_handler(CommandHandler("add_word", cmd_add_word))
    app.add_handler(CommandHandler("del_word", cmd_del_word))
    app.add_handler(CommandHandler("list_words", cmd_list_words))
    app.add_handler(CommandHandler("add_reply", cmd_add_reply))
    app.add_handler(CommandHandler("del_reply", cmd_del_reply))

    # 注册普通消息监听
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))

    logging.info("🤖 机器人正在启动...")
    app.run_polling()

if __name__ == "__main__":
    main()