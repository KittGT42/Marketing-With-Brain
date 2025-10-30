"""
Генерація Refresh Token з правильними credentials
"""

import os
from dotenv import load_dotenv
import webbrowser
import requests

load_dotenv()



# Замість хардкоднених значень
CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')

print("=" * 80)
print("🔐 ГЕНЕРАЦІЯ REFRESH TOKEN")
print("=" * 80)

# Перевірка
print("\n✓ Client ID:", CLIENT_ID)
print("✓ Client Secret:", CLIENT_SECRET)
print()

# OOB метод (для Desktop app)
auth_url = (
    f"https://accounts.google.com/o/oauth2/auth?"
    f"client_id={CLIENT_ID}&"
    f"redirect_uri=urn:ietf:wg:oauth:2.0:oob&"
    f"scope=https://www.googleapis.com/auth/adwords&"
    f"response_type=code&"
    f"access_type=offline&"
    f"prompt=consent"
)

print("🌐 Відкриваю браузер...")
print()
print("📋 Інструкції:")
print("   1. Увійдіть з Google акаунтом що має доступ до Google Ads")
print("   2. Дозвольте доступ")
print("   3. Скопіюйте КОД який покаже Google")
print("   4. Вставте код нижче")
print()
print("-" * 80)

# Відкриваємо браузер
webbrowser.open(auth_url)

# Чекаємо на код
code = input("\n📝 Вставте authorization code: ").strip()

if not code:
    print("❌ Код не введено")
    exit()

print(f"\n✓ Код отримано: {code[:25]}...")

# Обмін на токен
print("\n🔄 Обмінюю код на refresh token...\n")

token_url = "https://oauth2.googleapis.com/token"
data = {
    'code': code,
    'client_id': CLIENT_ID,
    'client_secret': CLIENT_SECRET,
    'redirect_uri': 'urn:ietf:wg:oauth:2.0:oob',
    'grant_type': 'authorization_code'
}

try:
    response = requests.post(token_url, data=data)

    if response.status_code == 200:
        tokens = response.json()
        refresh_token = tokens.get('refresh_token')

        if refresh_token:
            print("=" * 80)
            print("✅ УСПІХ! ВАШ REFRESH TOKEN:")
            print("=" * 80)
            print(refresh_token)
            print("=" * 80)
            print("\n📝 Додайте цей рядок у ваш .env файл:\n")
            print(f"GOOGLE_ADS_REFRESH_TOKEN={refresh_token}")
            print("\n" + "=" * 80)
            print("✅ Тепер можна переходити до тестування підключення!")
            print("=" * 80)
        else:
            print("⚠️  Refresh token не знайдено у відповіді")
            print("Повна відповідь:", tokens)
    else:
        print(f"❌ Помилка {response.status_code}:")
        print(response.json())

except Exception as e:
    print(f"❌ Помилка: {e}")