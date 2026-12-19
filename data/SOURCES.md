# Data sources

Every dataset used in this project gets an entry here **before** any code uses it.
No data has been downloaded yet (Phase 0 is setup only).

Template for each entry:

```
## <Short name>
- **Name:** full official title of the dataset or table
- **Publisher:** agency or organization
- **URL:** exact download page or API endpoint
- **Date downloaded:** YYYY-MM-DD
- **License / terms:** e.g. public domain (U.S. federal work), CC BY 4.0, data use agreement
- **Years / geography covered:**
- **Suppression rules:** what the publisher hides and why (e.g. counts under 10)
- **Notes:** anything a reader needs to interpret it
- **Used by:** which script reads it
```

Hand-built tables in `data/manual/` (for example the list of delivering hospitals)
also carry a `source_url` column on every row.
