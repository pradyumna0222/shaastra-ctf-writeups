# Every Clue Counts

**Category:** OSINT  
**Points:** 198

## Challenge overview

For this challenge, I was given only a small part of a retail receipt. The task was to identify the exact mall where the purchase had taken place.

The visible receipt information was:

```text
Expect More. Pay Less
Rec#: 0-1375-0044-9281
Items: Winter Gloves, Lip Balm, Deep Moisturizer
```

## Identifying the store

The first useful clue was the slogan, **“Expect More. Pay Less.”** This is associated with Target, so I used Target as the starting point for the search.

The next step was to interpret the receipt number:

```text
0-1375-0044-9281
```

According to the challenge's receipt-number format, the four-digit value `1375` identifies the Target store. I looked up Target store `T-1375` and found its listing:

<https://www.target.com/sl/mpls-nicollet-mall/1375>

The listing gave the following details:

- **Store name:** Target Minneapolis Nicollet Mall
- **Address:** 900 Nicollet Mall, Minneapolis, MN 55403

The items on the receipt, including winter gloves and moisturising products, were also consistent with a general retail purchase at this location.

## Flag format

The challenge asked for the mall name. Based on the identified address, the location text used in the flag is `900 Nicollet Mall`, formatted in uppercase with underscores.

**Flag:** `Shaastra{900_NICOLLET_MALL}`
