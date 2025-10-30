from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

client = GoogleAdsClient.load_from_storage("google-ads.yaml")
ga_service = client.get_service("GoogleAdsService")

MCC_ID = str(client.login_customer_id)  # ваш менеджерський

def get_leaf_accounts(manager_id: str):
    query = """
    SELECT
      customer_client.id,
      customer_client.descriptive_name,
      customer_client.manager,
      customer_client.level
    FROM customer_client
    WHERE customer_client.level >= 1
    """
    leaves = []
    stream = ga_service.search_stream(customer_id=manager_id, query=query)
    for batch in stream:
        for row in batch.results:
            cc = row.customer_client
            if not cc.manager:
                leaves.append((str(cc.id), cc.descriptive_name))
    return leaves

GAQL = """
SELECT
  customer.id,
  customer.descriptive_name,
  campaign.id,
  campaign.name,
  campaign.status,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.conversions,
  metrics.conversions_value
FROM campaign
WHERE segments.date DURING LAST_30_DAYS
"""

def fetch_campaign_metrics(customer_id: str):
    stream = ga_service.search_stream(customer_id=customer_id, query=GAQL)
    for batch in stream:
        for row in batch.results:
            c, m = row.campaign, row.metrics
            yield {
                "customer_id": row.customer.id,
                "customer_name": row.customer.descriptive_name,
                "campaign_id": c.id,
                "campaign_name": c.name,
                "status": c.status,
                "impr": m.impressions,
                "clicks": m.clicks,
                "cost": m.cost_micros / 1_000_000,
                "conv": m.conversions,
                "conv_value": m.conversions_value,
            }

if __name__ == "__main__":
    leaves = get_leaf_accounts(MCC_ID)
    print("Leaf accounts:", leaves)  # переконайся, що тут не MCC

    for cid, cname in leaves:
        print(f"\n=== {cname} ({cid}) ===")
        try:
            for r in fetch_campaign_metrics(cid):
                print(r)
        except GoogleAdsException as e:
            print("ERROR for", cid, e)