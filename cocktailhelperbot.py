import json
import random
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
import os 
from dotenv import load_dotenv

load_dotenv()

token = os.getenv('TOKEN')

bot = Bot(token)
dp = Dispatcher(storage=MemoryStorage())

with open('cocktails.json', 'r', encoding='utf-8') as f:
    cocktails = json.load(f)

# pattern to search in cocktails.json
cocktails_index = {
    name.lower(): name
    for name in cocktails.keys()
}

# Buttons
kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='Cocktails list')],
        [KeyboardButton(text='Random cocktail')],
        [KeyboardButton(text='Alcohol type')],
    ]
)

# command /start
@dp.message(Command('start'))
async def start(message: types.Message):
    await message.answer(
        "Hi! I'm a cocktail guide bot. Choose what you want to do:",
        reply_markup=kb
    )

# command /cocktails list
@dp.message(F.text.casefold()=='cocktails list')
async def show_all_cocktails(message: types.Message):
    cocktail_names = sorted(cocktails.keys())
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=name, callback_data=f'cocktail_{name}')]
            for name in cocktail_names
        ]
    )
    await message.answer('cocktails list:', reply_markup=keyboard)

# alcohol bases
@dp.message(F.text == 'Alcohol type')
async def show_alcohol_bases(message: types.Message):
    bases = sorted(set(data.get('alcohol_type', '').capitalize()for data in cocktails.values() if data.get('alcohol_type')))

    if not bases:
        await message.answer("can't find this type of alcohol.")
        return 
    
    builder = InlineKeyboardBuilder()
    for base in bases:
        builder.button(text=base, callback_data=f'base_{base.lower()}')
    builder.adjust(2)

    await message.answer('choose alcohol type:', reply_markup=builder.as_markup())

# random cocktail /random
@dp.message(F.text.casefold()=='random cocktail')
async def random_cocktail(message: types.Message):
    name = random.choice(list(cocktails.keys()))
    data = cocktails[name]

    text = (
        f"<b>{name}</b>\n\n"
        f"<b>ingredients:</b> {', '.join(data['ingridients'])}\n"
        f"<b>recipe:</b> {data['recipe']}"
    )
    await message.answer(text, parse_mode="HTML")

# alcohol list sorted by type 
@dp.callback_query(F.data.startswith('base_'))
async def send_coctails_by_base(callback: types.CallbackQuery):
    base = callback.data.replace('base_','')

    results = [
        name for name, data in cocktails.items()
        if data.get('alcohol_type','').lower() == base
    ]

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=name, callback_data=f'cocktail_{name}')]
            for name in results
        ]
    )

    await callback.message.answer(
        f'cocktail made with {base.capitalize()}:',
        reply_markup=keyboard
    )
    await callback.answer()

# cocktail detail
@dp.callback_query(F.data.startswith('cocktail_'))
async def send_cocktail_detail(callback: types.CallbackQuery):
    name = callback.data.replace('cocktail_', '')

    if name not in cocktails:
        await callback.message.answer("didn't find your cocktail")
        await callback.answer()
        return
    
    data = cocktails[name]

    text = (
        f"<b>{name}</b>\n\n"
        f"<b>Ingredients:</b>\n" +
        "\n".join(data.get("ingridients", [])) +
        f"\n\n<b>Recipe:</b>\n{data.get('recipe', 'No recipe available.')}"
    )

    if data.get('alcohol_type'):
        text += f"\n\n<b>Alcohol type:</b> {data['alcohol_type'].capitalize()}"

    await callback.message.answer(text, parse_mode="HTML")
    await callback.answer()

# cocktail recipe only
@dp.callback_query(F.data.startswith('recipe_'))
async def send_cocktail_recipe_only(callback: types.CallbackQuery):
    name = callback.data.replace('recipe_', '')

    if name not in cocktails:
        await callback.message.answer("can't find cocktail.")
        await callback.answer()
        return
    
    data = cocktails[name]

    text = (
        f'<b>{name}</b>\n\n'
        f"<b>recipe:</b>\n{data.get('recipe', 'no recipe')}"
    )

    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()

# back button
@dp.callback_query(F.data == 'back_to_list')
async def back_to_list(callback: types.CallbackQuery):
    cocktail_names = sorted(cocktails.keys())

    builder = InlineKeyboardBuilder()
    for name in cocktail_names:
        builder.button(text=name, callback_data=f'cocktail_{name}')
    builder.adjust(2)

    await callback.message.edit_text('cocktails list:', reply_markup=builder.as_markup())
    await callback.answer()

# search by cocktail name
@dp.message(F.text)
async def get_cocktail_by_name(message: types.Message):
    query = message.text.strip().lower()

    if query in cocktails_index:
        real_name = cocktails_index[query]
        data = cocktails[real_name]

        text = (
            f"<b>{real_name}</b>\n\n"
            f"<b>Ingredients:</b> {', '.join(data.get('ingridients', []))}\n"   
            f"<b>Recipe:</b> {data.get('recipe')}"
        )
        await message.answer_photo(
            photo=data["image"],
            caption=text,
            parse_mode="HTML"
        )
    else:
        await message.answer("Did not find this cocktail. Pick one from the list above.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
