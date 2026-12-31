# Memo: delivery promises at Olist

**To:** Director of Operations (a role assumed for this exercise)
**From:** Avinaya Khadka
**Decision needed:** approve a test of model-based delivery dates and a change to the review survey

## The short version

Do not shorten delivery promises now. A model can cut late orders by about 34%, but it does so by promising 1.6 more days on average. Test that trade with real customers before a rollout. Separately, stop asking for a review before the parcel arrives.

## What we know

- 6.8% of 89,852 delivered orders came late, although the average promise was 12 days longer than the average delivery.
- On 32,802 later orders, rules fixed in advance gave 4.8% late with 25.4 days promised. Olist's own dates gave 7.2% with 23.8.
- In March 2018 parcels slowed down while promises became shorter. Late orders rose to 18.6%.
- In 74% of late orders the seller had handed over in time, so work with sellers alone will not fix most delays.
- 84% of customers with a late order had the survey by the day of arrival. Those reviews are 0.9 stars lower at the same delay.

## What we do not know

- Whether longer dates put buyers off. The data has no visits that ended without an order.
- What a late order costs. The simulator needs your figures. With its example costs, the change would not pay for itself in the first year.
- Whether late customers leave. The signs point that way, but the range includes no effect in most versions.

## What I ask you to approve

| Step | Why | Stop if |
|---|---|---|
| Run the model unseen for 8 weeks | Confirms the result on new orders | Its late rate is above Olist's own |
| Test the dates on half of the customers | Measures sales as well as late orders | Sales fall below the agreed limit |
| Move the survey to after arrival, for half of late orders | Cheap, and it can be undone in a day | Fewer customers answer |
| Contact the 102 flagged sellers, with a comparison group | They have 33% of missed deadlines | No gain over the group not contacted |

## Risks

The model did not foresee March 2018 (14.7% late). A monitor would have been in alarm then, but it had been since Black Friday, so it needs a person to judge it. Rates come from 2017 and 2018 and must be checked on current orders.
