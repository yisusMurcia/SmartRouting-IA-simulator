# 1. Separation of `Location` as an independent master catalog
## Context
Every operational schedule requires recording the geographic point or city where the shift begins. If this data is stored as a free-text attribute (`VARCHAR`/`CHAR`) directly inside the `Schedule` table, there is a high risk of inconsistencies due to typographical errors (e.g., *"Bogotá"*, *"Bogota"*, *"Bgta"*) or the entry of locations unauthorized by operations.
## Decision
`Location` was extracted as an independent entity with `city` as its primary key (`PK`), linked to `Schedule` via a `1:N` relationship and a foreign key constraint (`FK`).
## Consequences
  * *Positive:* Referential integrity is enforced at the database engine level, preventing shifts from being inserted in cities that have not been previously approved and registered in the catalog. It simplifies future queries grouped by location without requiring text cleanup.
  * *Negative / Trade-offs:* Requires any new city to be registered first in `Location` before schedules can be assigned there, adding a prior administrative step.
