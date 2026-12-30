# Where the data comes from

**Real:** USAID, "Supply Chain Shipment Pricing Data" (SCMS Delivery History), 10,324 delivery lines
from 2006 to 2015. Official page: https://data.usaid.gov/d/a3rc-nmf6. The copy here came from the public
GitHub repository `suheb1231/SCMS-Delivery-History-Dataset`, because the official site could not be
reached during the build. It has not been compared with the original file.

**Licence:** the catalogue entry names CC BY-ND 4.0, which does not allow sharing changed versions, but its own rights text says CC BY.
Credit for the original data goes to USAID. Check the licence yourself before you reuse the data or the Excel files. If the owner of the
data objects to this copy, it will be removed.

**Used here:** 2,061 lines from 2013 to 2015 that suppliers shipped directly, from the 15 suppliers with
at least 20 lines. Supplier names are replaced by codes (SUP-01 to SUP-15).

**Made up for this project:**

- All short deliveries. The real data has only one quantity per line, so "delivered" was copied from
  "ordered" and then reduced in about 3% of the lines.
- All data errors (missing values, wrong quantities, duplicates), in about 4% of the lines.
- All supplier emails in `messages/`.
- The status of the cases: lines planned before April 2015 count as closed.

Every planted change is listed in `planted_changes.csv`. Lateness is real and was not changed. USAID itself
warns against drawing conclusions about lead times by product or country from this data.
