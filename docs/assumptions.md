# Rules and assumptions

The checks, stages and rules are invented for this lab. They come from no manufacturer, standard or contract.

| Limit | Value |
|---|---|
| Items per packet | 12 |
| Records per packet | 64 |

## Assumptions about the packet

- The item list is complete. An item that is not listed is not reported as missing.
- Every result for the listed items is included. A missing failure looks exactly like a test that never failed.
- A revision number stands for one configuration. The program cannot tell when somebody reuses it.
- Days count on one shared calendar that starts wherever the reviewer likes.
- A repair report means that somebody said the work was done.

## Why each check stands alone

One device can have a door contact and a camera. They fail for different reasons, so a pass of one says nothing about the other. The same holds for two cameras on two devices. Evidence therefore belongs to one pair of device and check.

## Why the issue number is reserved in advance

Each item keeps one issue number for all its repair cycles. A retest has to name that number, which ties the proof to the item it is about. A record that names another issue points to a mix-up in the packet, and guessing which half is right would hide it.

## Why a conflict outranks everything

A site test that passed and failed on one day has no single result. Choosing the pass would hide a failure. Choosing the failure would invent an order that the records do not give. The program does neither and asks for corrected facts.

## Why an early failure survives the factory pass

A failure seen on site before the factory pass is still a known fault. A factory pass is no site test, so it cannot show that the site problem went away. The item starts as OPEN and needs a repair report and a linked retest.

## Why a failed factory test needs a new revision

A second factory session means that something changed. The packet for the new revision starts from its own evidence.
