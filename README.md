# Which orders are likely to arrive late?

[Read the notebook](analysis.ipynb) · [View 50 sample orders](data/example.csv) · [Get the full Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [See the SQL](orders.sql)

Suppose a dispatch team can review about one in ten orders. Should it prioritise the orders a model flags, or start with the shortest delivery promises?

The first comparison includes every approval, even if the carrier collected the parcel that day. **The answer changed over time.** In April and May the model found more late orders. In July and August the simple rule found 67 more, with exactly the same number of checks.

| Period in 2018 | Reviews per method | Late orders found by logistic regression | Late orders found by shortest promise |
| --- | ---: | ---: | ---: |
| [April and May](reports/validation.csv) · choose a model | 1,334 | 213 | 50 |
| [July and August](reports/test.csv) · final test | 1,213 | 95 | 162 |

Of 11,874 orders in the final test, 593 arrived after the promised calendar day. The simple rule caught 27.3% of those delays, compared with 16.0% for the model. Even the better rule missed most delays.

## Could the team still act on those orders?

Suppose the team makes its list just before midnight. By then 2,231 of the 11,874 orders were already with a carrier. The original shortest promise list included 349 of them.

The [second comparison](reports/dispatch.csv) keeps the same daily limit. Skip parcels already collected and move down the list until the slots are full or there are no more orders. Two slots went unused across the period.

| July and August 2018 | Already collected in the original list | Reviews still possible after refilling | Late orders in the new list |
| --- | ---: | ---: | ---: |
| Shortest promise | 349 | 1,211 | 187 |
| Logistic regression | 240 | 1,211 | 90 |

This follow-up used the same test months after seeing the first results. The [code](dispatch.py) assumes the team can see a handoff as soon as it happens. The handoff time only decides whether an order is still available for review. It never goes into the model.

I would try the shortest promise rule on a small queue and record what the team could change. Finding 187 late orders does not tell us how many delays an earlier call to the seller would prevent.

![Late deliveries as a percentage of orders approved each month](reports/delays.png)

## Where I would look first

- In Maranhão (MA), 125 of 704 orders were late, the highest rate among [destinations](reports/states.csv) with at least 500 orders. I would compare promised transit times with actual carrier performance there.
- Among orders with reviews, late orders averaged 2.27 stars compared with 4.29 for on-time orders. This association alone cannot tell us how much a faster delivery would improve ratings.
- The [seller table](reports/sellers.csv) covers single-seller orders and requires at least 100 orders per seller. Comparing sellers fairly would also require adjusting for their routes and product mix.

## How I tested it

[SQLite](orders.sql) combines six Olist tables into 95,082 completed orders with valid delivery timelines. It totals items and averages reviews separately before joining them, so multiple reviews cannot inflate an order value.

At approval, the model can use the destination, seller state, parcel weight, value, shipping fee, calendar details and promised window. Later reviews and actual delivery dates stay out of the inputs.

I trained on completed orders before April 2018. I compared logistic regression, random forest and XGBoost on April and May approvals delivered by July. June allows time for those outcomes to arrive. Logistic regression ranked best by average precision. I froze the model before checking July and August.

Each method ranks a full day's approvals and flags the top 10%, rounded up. Ties follow approval order. Both comparisons use this limit. The second skips handoffs recorded before the next midnight in the dataset’s local time. Cancelled and unresolved orders are outside the study.

## Explore the Power BI report

Download and extract the [whole repository](https://github.com/arnavjena/ecommerce-delivery-delays/archive/refs/heads/main.zip). In Power BI Desktop on Windows, open [Delivery.pbip](powerbi/Delivery.pbip) with the adjacent report and model folders in place. Click **Refresh**. The project embeds the [monthly](reports/months.csv) and [state](reports/states.csv) summaries. Each page uses total late orders divided by total orders for the late share.

The project files were checked against Microsoft's report schemas. Desktop rendering and refresh still need a Windows check. The chart and CSVs above work independently.

## Run the analysis

Use Python 3.12 in the project folder. Choose **Run All Cells** in JupyterLab.

```bash
python -m pip install -r requirements.txt jupyterlab
python -m pytest -q
python -m jupyterlab analysis.ipynb
```

Keep the ZIP in `cache/olist.zip` for the handoff times. The notebook downloads the [Kaggle archive](https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce) on the first run. If Kaggle asks for sign-in, download the Brazilian E-Commerce Public Dataset by Olist from the link at the top. Save the unopened ZIP as `cache/olist.zip`, then run `python prepare.py` before rerunning the notebook. Run `python powerbi.py` to rebuild the Power BI files from the summaries.

**Data credit** · Olist and collaborators, [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). The sample removes order and seller IDs. The sample and derived data are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
