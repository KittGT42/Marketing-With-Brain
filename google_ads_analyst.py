import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from google.ads.googleads.client import GoogleAdsClient
import anthropic
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import io
import csv

# Завантаження змінних середовища
load_dotenv()


class GoogleAdsAnalyst:
    def __init__(self):
        # Ініціалізація Google Ads клієнта
        self.google_ads_client = GoogleAdsClient.load_from_dict({
            "developer_token": os.getenv("GOOGLE_ADS_DEVELOPER_TOKEN"),
            "client_id": os.getenv("GOOGLE_ADS_CLIENT_ID"),
            "client_secret": os.getenv("GOOGLE_ADS_CLIENT_SECRET"),
            "refresh_token": os.getenv("GOOGLE_ADS_REFRESH_TOKEN"),
            "login_customer_id": os.getenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID"),
            "use_proto_plus": True
        })

        self.customer_id = os.getenv("GOOGLE_ADS_CUSTOMER_ID").replace("-", "")

        # Ініціалізація Anthropic клієнта
        self.anthropic_client = anthropic.Anthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY")
        )

        # Ініціалізація Slack клієнта
        self.slack_client = WebClient(token=os.getenv("SLACK_BOT_TOKEN"))
        self.slack_channel = os.getenv("SLACK_CHANNEL_ID")

    def get_monday_date(self, weeks_ago):
        """Отримати дату понеділка N тижнів тому"""
        today = datetime.now()
        days_since_monday = today.weekday()  # 0 = Monday
        last_monday = today - timedelta(days=days_since_monday)
        target_monday = last_monday - timedelta(weeks=weeks_ago)
        return target_monday.strftime('%Y-%m-%d')

    def fetch_google_ads_data(self, date):
        """Отримати дані з Google Ads за вказану дату"""
        ga_service = self.google_ads_client.get_service("GoogleAdsService")

        query = f"""
            SELECT  
                campaign.name, 
                segments.week,
                metrics.cost_micros,
                metrics.impressions,
                metrics.clicks,
                metrics.conversions
            FROM campaign 
            WHERE segments.week = '{date}'
        """

        try:
            search_request = self.google_ads_client.get_type("SearchGoogleAdsRequest")
            search_request.customer_id = self.customer_id
            search_request.query = query

            response = ga_service.search(request=search_request)

            results = []
            for row in response:
                results.append({
                    'campaign_name': row.campaign.name,
                    'segments_week': row.segments.week,
                    'metrics_costMicros': row.metrics.cost_micros,
                    'metrics_impressions': row.metrics.impressions,
                    'metrics_clicks': row.metrics.clicks,
                    'metrics_conversions': row.metrics.conversions
                })

            return results
        except Exception as e:
            print(f"Помилка при отриманні даних: {e}")
            return []

    def convert_to_csv(self, data):
        """Конвертувати дані в CSV формат"""
        if not data:
            return ""

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

        return output.getvalue()

    def analyze_with_claude(self, two_weeks_ago_csv, last_week_csv):
        """Аналіз даних за допомогою Claude"""
        prompt = f"""You are an AI assistant tasked with analyzing Google Ads performance data and reporting significant changes. You will be provided with data for last week and data from 2 weeks ago. Your goal is to identify and report any notable differences between the two periods.

Here is the data from two weeks ago:
<two_weeks_ago_data>
{two_weeks_ago_csv}
</two_weeks_ago_data>

Here is the data for last week:
<last_week_data>
{last_week_csv}
</last_week_data>

Analyze both sets of data carefully, comparing the metrics between last week and this week. Pay attention to key performance indicators such as impressions, clicks, click-through rate (CTR), conversions, conversion rate, cost per click (CPC), and return on ad spend (ROAS).

For the purpose of this analysis, consider a change to be significant if it meets any of the following criteria:
1. A percentage change of 10% or more (positive or negative) for any metric
2. Any change in trend direction (e.g., from increasing to decreasing)
3. Any new metrics that weren't present in the previous week's data
4. Any metrics that were present last week but are missing this week

Identify all significant changes based on these criteria. For each significant change, provide:
1. The metric that changed
2. The values for both weeks
3. The percentage change
4. A brief explanation of the potential impact of this change

Significant changes should be grouped by campaign, such that if a specific campaign has multiple metrics experiencing a significant change these should all be listed together in one finding rather than separately.

After identifying individual changes, provide a summary of overall performance trends, highlighting whether the account's performance has generally improved, declined, or remained stable.

Present your findings in the following format:

<analysis>
<significant_changes>
[List each significant change here, following the format described above]
</significant_changes>

<overall_summary>
[Provide a concise summary of overall performance trends]
</overall_summary>
</analysis>

Ensure that your analysis is thorough, accurate, and focuses on the most important changes that could impact the advertising strategy. If you need to make any assumptions or if there's any ambiguity in the data, state this clearly in your analysis."""

        try:
            message = self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=8000,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return message.content[0].text
        except Exception as e:
            print(f"Помилка при аналізі Claude: {e}")
            return None

    def send_to_slack(self, analysis):
        """Відправити аналіз в Slack"""
        try:
            response = self.slack_client.chat_postMessage(
                channel=self.slack_channel,
                text=f"📊 *Google Ads Weekly Analysis*\n\n{analysis}"
            )
            print(f"Повідомлення відправлено в Slack: {response['ts']}")
        except SlackApiError as e:
            print(f"Помилка при відправці в Slack: {e.response['error']}")

    def run_weekly_analysis(self):
        """Основна функція для запуску аналізу"""
        print("🚀 Запуск щотижневого Google Ads аналізу...")

        # Отримання дат
        two_weeks_ago_date = self.get_monday_date(2)
        last_week_date = self.get_monday_date(1)

        print(f"📅 Дата 2 тижні тому: {two_weeks_ago_date}")
        print(f"📅 Дата минулого тижня: {last_week_date}")

        # Отримання даних з Google Ads
        print("\n📥 Завантаження даних за 2 тижні тому...")
        two_weeks_ago_data = self.fetch_google_ads_data(two_weeks_ago_date)

        print("📥 Завантаження даних за минулий тиждень...")
        last_week_data = self.fetch_google_ads_data(last_week_date)

        if not two_weeks_ago_data or not last_week_data:
            print("❌ Не вдалося отримати дані з Google Ads")
            return

        # Конвертація в CSV
        print("\n🔄 Конвертація даних в CSV формат...")
        two_weeks_ago_csv = self.convert_to_csv(two_weeks_ago_data)
        last_week_csv = self.convert_to_csv(last_week_data)

        # Аналіз за допомогою Claude
        print("\n🤖 Аналіз даних за допомогою Claude...")
        analysis = self.analyze_with_claude(two_weeks_ago_csv, last_week_csv)

        if not analysis:
            print("❌ Помилка при аналізі")
            return

        print("\n✅ Аналіз завершено!")
        print("\n" + "=" * 50)
        print(analysis)
        print("=" * 50)

        # Відправка в Slack
        print("\n📤 Відправка результату в Slack...")
        self.send_to_slack(analysis)

        print("\n✅ Процес завершено!")


if __name__ == "__main__":
    analyst = GoogleAdsAnalyst()
    analyst.run_weekly_analysis()