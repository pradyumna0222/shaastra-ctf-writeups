# Every Clue Counts

- **Category:** OSINT
- **Points:** 199
- **Event:** Shaastra
- **Author:** K Teja

## Challenge

> During a routine background verification, an investigator recovered a partial transcription of a retail receipt from a suspect's cloud backup. The store name, logo, address, barcode, date and payment details are all missing. Only the transaction footer and item list survived.
>
> The suspect claims they were out of the country on the day of purchase, and that they went to "some mall".
>
> Receipt fragment:
>
> ```
> Expect More. Pay Less
> Rec#: 0-1375-0044-9281
> Items: Winter Gloves, Lip Balm, Deep Moisturizer
> ```
>
> Using only what's on the receipt, find exactly where this transaction took place.
>
> Flag format: `Shaastra{NAME_OF_THE_MALL}`: the official name of the mall, uppercase, spaces as underscores, no locality name (e.g. `Shaastra{PHOENIX_MARKETCITY}`).

No files were provided. The receipt text above is the only input.

## TL;DR

"Expect More. Pay Less." is the slogan of the US retailer Target. On a Target receipt, the second field of the `REC#` number is the store number, so this purchase was made at store T-1375. That store is Target's flagship urban store at 900 Nicollet Mall in downtown Minneapolis, so the mall is Nicollet Mall.

## Solution

### 1. Read the receipt fragment

The challenge gives three clues: a slogan, a receipt number and a list of items. The store name and address have been removed, so the retailer has to be worked out from the slogan and the location from the receipt number.

![step](img/01-challenge.png)

```
Expect More. Pay Less
Rec#: 0-1375-0044-9281
Items: Winter Gloves, Lip Balm, Deep Moisturizer
```

### 2. Identify the retailer and the store number

"Expect More. Pay Less." is the long-standing slogan of Target Corporation, a US retailer. This matches the suspect's claim of being "out of the country" (from India, where Shaastra is held).

Target receipts print the receipt number in the form `<register>-<STORE#>-<transaction>-<sequence>`. Splitting `0-1375-0044-9281` this way gives store number **1375** (T-1375).

Looking up store 1375 on target.com returns the store page slug `mpls-nicollet-mall`. Waymarking confirms that Target T-1375 is at 900 Nicollet Mall in downtown Minneapolis, Minnesota. It is Target's flagship urban store and opened on 10 October 2001. The items (winter gloves, lip balm, deep moisturizer) fit a cold Minnesota winter, which supports the result.

![step](img/02-store.png)

```
web search "Expect More. Pay Less"              -> Target Corporation slogan
web search "Target store T-1375"
target.com store page https://www.target.com/sl/mpls-nicollet-mall/1375
waymarking https://www.waymarking.com/waymarks/wm3FWD_Target_Downtown_Minneapolis_MN
  -> Target T-1375, 900 Nicollet Mall, Downtown Minneapolis, MN
```

### 3. Build the flag

The "some mall" the suspect mentioned is the store's mall address: 900 Nicollet Mall. Nicollet Mall is a pedestrian mall, so the expected answer includes the street number. The flag format asks for uppercase with spaces as underscores and no locality name ("Minneapolis" is left out). Note: `NICOLLET_MALL`, `RETEK_ON_THE_MALL`, `900_NICOLLET` and `TARGET_PLAZA` were all rejected; `900_NICOLLET_MALL` is the accepted answer.

![step](img/03-flag.png)

```
900 Nicollet Mall -> 900_NICOLLET_MALL -> Shaastra{900_NICOLLET_MALL}
```

## Exploit / solve script

There is no solve script. This is an OSINT challenge, solved entirely by web lookups. The reasoning chain was:

```
Slogan "Expect More. Pay Less."     -> retailer = Target (USA)
Rec# 0-1375-0044-9281               -> register 0, store 1375, txn 0044, seq 9281
Store T-1375 lookup                 -> 900 Nicollet Mall, Downtown Minneapolis, MN
Winter gloves / lip balm / moisturizer -> consistent with a Minnesota winter
"Some mall" + no locality           -> 900_NICOLLET_MALL
```

## Flag

```
Shaastra{900_NICOLLET_MALL}
```

## Takeaways

- Slogans identify retailers. Even with the name and logo removed, a tagline such as "Expect More. Pay Less." points straight to Target.
- On a Target receipt, the second field of the `REC#` number is the store number. Receipt numbers often encode store and register identifiers.
- A store number lookup (the retailer's store locator, or community sites such as Waymarking) gives the exact location, which is enough to name the mall.
- Contextual details such as the items bought (cold-weather goods) are useful for checking the conclusion.

## References

- Target store page: https://www.target.com/sl/mpls-nicollet-mall/1375
- Waymarking, Target Downtown Minneapolis: https://www.waymarking.com/waymarks/wm3FWD_Target_Downtown_Minneapolis_MN
