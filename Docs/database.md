# Database Documentation: Fleet and Schedule Management

## 1. Business Rules

### Cardinality and Participation Rules
* **RN-01 (Schedule assignment):** A driver can have multiple assigned schedules (`1:N`), but every schedule must belong to a single driver (total participation of the weak entity `Schedule`).
* **RN-02 (Starting location):** Every schedule starts at a single location registered in the catalog (`N:1`), while a location can be the starting point for multiple schedules.
* **RN-03 (Vehicle operation):** A driver can be assigned several vehicles (`1:N`), but each vehicle is operated by a single driver.
* **RN-04 (Vehicle classification):** Every vehicle belongs to a single vehicle type (`N:1`), and a vehicle type can group multiple vehicles.

### Integrity and Domain Rules
* **RN-05 (Shift identification):** A schedule is uniquely identified by combining the driver's identification (`id_number`), `date`, and `start_time`, allowing a driver to have more than one shift on the same day without collisions.
* **RN-06 (Temporal consistency):** In every schedule record, `end_time` must be strictly later than `start_time` (`end_time > start_time`).
* **RN-07 (Controlled location catalog):** Free-text location entries are not allowed; any city recorded in a schedule must already exist in the `Location` table.
* **RN-08 (Positive physical values):** The attributes `fuel_capacity`, `max_capacity`, `weight`, `alpha`, and `beta` must be numeric values greater than zero (`> 0`).

---

## 2. Architecture Decision Records (ADRs)

### ADR-01: Separation of `Location` as an independent master catalog
* **Context:** Every operational schedule requires recording the geographic point or city where the shift begins. If this data is stored as a free-text attribute (`VARCHAR`/`CHAR`) directly inside the `Schedule` table, there is a high risk of inconsistencies due to typographical errors (e.g., *"Bogotá"*, *"Bogota"*, *"Bgta"*) or the entry of locations unauthorized by operations.
* **Decision:** `Location` was extracted as an independent entity with `city` as its primary key (`PK`), linked to `Schedule` via a `1:N` relationship and a foreign key constraint (`FK`).
* **Consequences:**
  * *Positive:* Referential integrity is enforced at the database engine level, preventing shifts from being inserted in cities that have not been previously approved and registered in the catalog. It simplifies future queries grouped by location without requiring text cleanup.
  * *Negative / Trade-offs:* Requires any new city to be registered first in `Location` before schedules can be assigned there, adding a prior administrative step.

---

### ADR-02: Modeling `Schedule` as a weak entity dependent on `Driver`
* **Context:** A schedule represents the programming of a work shift (date, start time, and end time). Within the business domain, an isolated shift has no identity of its own or operational utility unless it is linked from creation to a responsible driver. Furthermore, the same driver can cover multiple shifts across different days or time slots.
* **Decision:** `Schedule` was modeled as a weak entity with total participation regarding `Driver`, forming its composite primary key using the foreign key `id_number` (from the driver) together with its partial discriminators `date` and `start_time`.
* **Consequences:**
  * *Positive:* Accurately reflects the business's existential dependency and prevents the creation of "orphan" shifts without an assigned driver. The composite key ensures a driver cannot have two shifts overlapping at the exact same date and start time.
  * *Negative / Trade-offs:* If vacant shift templates (without an assigned driver yet) or shift reassignments from one driver to another without deleting the record are required in the future, `Schedule` will need to be refactored into a strong entity with a surrogate `schedule_id`.

---

### ADR-03: Controlled nullability in `Driver` names and surnames
* **Context:** When registering drivers' personal data, the cultural and legal structure of identification varies among individuals: while some have two given names and two surnames, others have a single given name or a single legal surname.
* **Decision:** The full name was decomposed into four atomic attributes (`first_name`, `middle_name`, `last_name`, `second_last_name`), enforcing mandatory values (`NOT NULL`) only on the first name and primary last name, while allowing `NULL` values for the middle name and second last name.
* **Consequences:**
  * *Positive:* Avoids forcing users to fill empty fields with junk characters (such as hyphens `"-"`, periods `"."`, or blank spaces) and facilitates searches, sorting, and formal report generation by surname.
  * *Negative / Trade-offs:* Queries or interfaces displaying the driver's full name must explicitly handle `NULL` values (for example, using `CONCAT_WS` or `COALESCE` in SQL) to avoid null strings or double blank spaces.

---

## 3. Data Dictionary

### Table: `Driver`
Stores basic identification information for authorized drivers.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id_number` | `VARCHAR(20)` | `PK` | `NOT NULL` | Unique identity document number of the driver. |
| `first_name` | `VARCHAR(50)` | — | `NOT NULL` | Driver's first given name. |
| `middle_name` | `VARCHAR(50)` | — | `NULL` | Driver's middle name (optional). |
| `last_name` | `VARCHAR(50)` | — | `NOT NULL` | Driver's primary last name. |
| `second_last_name` | `VARCHAR(50)` | — | `NULL` | Driver's second last name (optional). |

### Table: `Location`
Master catalog of valid cities where operational shifts begin.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `city` | `VARCHAR(100)` | `PK` | `NOT NULL` | Official and unique name of the starting city or hub (`RN-07`). |

### Table: `Schedule` (Weak Entity)
Records scheduled shifts per driver and their starting point.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id_number` | `VARCHAR(20)` | `PK`, `FK` -> `Driver` | `NOT NULL` | Identification of the driver owning the schedule (`RN-01`). |
| `date` | `DATE` | `PK` (partial) | `NOT NULL` | Scheduled date for the shift (`RN-05`). |
| `start_time` | `TIME` | `PK` (partial) | `NOT NULL` | Shift start time (`RN-05`). |
| `end_time` | `TIME` | `CHECK (> start_time)` | `NOT NULL` | Shift end time (`RN-06`). |
| `city` | `VARCHAR(100)` | `FK` -> `Location` | `NOT NULL` | Starting city of the route (`RN-02`, `RN-07`). |

### Table: `Vehicle_Type`
Technical catalog defining operational characteristics and physical parameters by vehicle category.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `type` | `VARCHAR(50)` | `PK` | `NOT NULL` | Unique name or code of the vehicle category. |
| `max_capacity` | `DECIMAL(10,2)` | `CHECK (> 0)` | `NOT NULL` | Maximum allowed load or passenger capacity (`RN-08`). |
| `weight` | `DECIMAL(10,2)` | `CHECK (> 0)` | `NOT NULL` | Nominal weight or curb weight of the vehicle type (`RN-08`). |
| `alpha` | `DECIMAL(8,4)` | `CHECK (> 0)` | `NOT NULL` | Technical/operational parameter alpha of the model (`RN-08`). |
| `beta` | `DECIMAL(8,4)` | `CHECK (> 0)` | `NOT NULL` | Technical/operational parameter beta of the model (`RN-08`). |

### Table: `Vehicle`
Inventory of active vehicles associated with a type and assigned to a driver.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `license_plate` | `VARCHAR(10)` | `PK` | `NOT NULL` | Unique vehicle registration plate. |
| `fuel_capacity` | `DECIMAL(8,2)` | `CHECK (> 0)` | `NOT NULL` | Maximum fuel tank capacity (`RN-08`). |
| `id_number` | `VARCHAR(20)` | `FK` -> `Driver` | `NOT NULL` | Responsible driver assigned to the vehicle (`RN-03`). |

## 4. Entity-Relationship Diagram (ERD)
The following diagram illustrates the relationships between the entities in the fleet and schedule management system:
![ERD Diagram](img/erd_diagram.png)