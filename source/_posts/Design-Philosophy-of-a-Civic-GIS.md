---
title: "Design Philosophy of a Civic GIS: Eight Principles for a System of Record"
date: 2026-12-27 10:00:00
tags:
  - GIS
  - System Design
  - Data Modeling
  - Civic Data
  - Land Information
categories:
  - GIS Development
---

A land information system usually holds the following information:

- **Survey parcels.** Land is subdivided by survey into lots and parcels.
- **DA parcels.** Until a survey plan is registered, land being subdivided is identified temporarily as development-agreement (DA) parcels.
- **Assessment parcels.** Properties are grouped into assessment parcels for taxation, each with a roll number.
- **Zoning parcels.** A zoning code is applied to groups of survey, DA or assessment parcels.
- **Permits.** Permits record what work was done, when and where.
- **Buildings and facilities.** These are developed under the provisions of permits.
- **Civic addresses.** Addresses are assigned to buildings and facilities.

This post sets out eight design principles for keeping all of these records in one system, then shows what that makes possible within a single assessment parcel.

---

## How is data stored?

### 1. One copy of the truth

Each collection of records is kept in exactly one place.

All seven kinds of record listed above are spatial features in the system: survey parcels, DA parcels, assessment parcels and zoning parcels as areas, buildings and facilities as outlines, and permits and civic addresses as points.

### 2. Decommissioned, not deleted

When the object a record describes is decommissioned, the record is marked **historic**, with the date, and stays in the system. A survey lot replaced by a new plan, an address taken out of use, a demolished building, a zoning parcel replaced by a rezoning, a facility removed from service: none of them is deleted.

Historic records stay searchable and keep their location, but they leave the current map and no longer answer location questions, so everything that reads "what is here now" sees only current records. Deleting is reserved for records that were entered by mistake.

This preserves all data, and it pays off in many ways. Because every record carries the date it became active and the date it became historic, the system can answer for any moment in the past, not just for today. For example, all the addresses that were active on a given date come from one simple query: those that had become active by then and had not yet become historic. The same works for the survey lots, buildings or zoning in force on the day a permit was issued, so old records can be read against the land as it was at the time.

### 3. Active and pending addresses are unique; historic ones may repeat

An address is identified by its parts, not by its point: street number and suffix (the "A" in 120A), street name, type and direction, unit type and number, city and province. Because decommissioned addresses are kept (principle 2), the rule has to tell current records from historic ones:

- **Unique while active or pending.** All the address parts, together with the status, must be unique when the status is active or pending (a pending address is assigned but not yet in use). So there is at most one active record and at most one pending record for any address.
- **A missing part counts as a value.** "120 Elm Street" with no unit and another "120 Elm Street" with no unit are the same address, so both can't be active. "Unit 2, 120 Elm Street" is a different address.
- **No uniqueness applies to historic addresses.** The same address may have been in use, decommissioned and assigned again several times, and each of those past lives is a historic record of its own. History can repeat; the present can't.

For example, 120 Elm Street is the address of an existing building, so its record is active. The owner plans to rebuild, and the new building will stand slightly away from the old one on the same lot. A second 120 Elm Street record is created at the new building's location, with status pending. That is allowed, since it differs from the first in status; a second active or a second pending 120 Elm Street would be refused. Later the old building is demolished and its address becomes historic, and the pending address becomes active when the new building is in use. Years after that, the new building is demolished too, and there are two historic 120 Elm Street records, each at its own location with its own dates:

| Moment | Old building's address | New building's address |
|---|---|---|
| Rebuild planned | active | pending |
| Old building demolished, new one in use | historic | active |
| New building demolished | historic | historic |

Nothing collides at any step, and each record still describes its own building.

The system enforces the rule on every change, wherever it comes from, so a duplicate current address can't be created by a careless edit or an import.

---

## What does location decide?

### 4. Store facts, compute what follows from location

Where a thing is decides much of what it belongs to. If an answer can be worked out from location, work it out when asked and never store it, so it can't go stale.

The parcel a permit lies in, the addresses and survey lots inside an assessment parcel, the parcel a building stands on: all are answered from location, every time they are asked.

Address datasets often carry area attributes: neighbourhood, ward, school division, snow-plow zone. Each can be read from a boundary map, and a stored copy is wrong the first time a boundary moves. Drop them.

### 5. Store a link only when location can't decide it

Some relationships are judgements: which permit built this house, which building an address belongs to. Location suggests an answer but cannot settle it. Those links are stored, and a person's decision outranks the computer's guess.

![Diagram: Permit and Address records point with dashed "lies in" arrows to a group of computed parcels (assessment, survey, DA, zoning); solid stored links run from Permit to Building, labelled create, modify, demolish, and from Address to Building, labelled is for](/images/civic-gis-fig1-stored-vs-computed.svg "Figure 1. Dashed: worked out from location whenever asked. Solid: stored, because location alone can't decide them.")

A building–permit link says what the permit did (created, modified or demolished the building), and an address may belong to a building. Automated tools can propose both from location and permit dates, but a link set by staff must survive the next automated run.

The rule of thumb: **if two careful people could disagree, store it; if location settles it, compute it.**

### 6. A permit lies on a point, not on an address or a parcel

This one needs the most argument, because many permit systems do the opposite.

A permit is work at a place. Addresses and parcels are labels over that place, and both change. Addresses are decommissioned or renumbered. New lots have no address yet. Parcels are subdivided or consolidated, and roll numbers are retired. Some work, such as a sewer line or a park building, never had an address or a parcel at all.

A permit keyed to an address or a parcel loses its place when the label changes. A permit on a **point** keeps it, and its address and parcels are read from whatever land fabric is current.

![Two panels. Left, 2019: a single lot, Lot 12 Plan 1001, with address 120 Elm St and a permit point. Right, after Plan 2045 is registered: the old lot is dashed and historic, two new lots 1 and 2 have addresses 118 and 122, the old address 120 is historic, and the same permit point now reads Lot 2](/images/civic-gis-fig2-permit-survives-subdivision.svg "Figure 2. The permit is never edited. After the subdivision, the same point reads the new lot; the old lot and address remain as history.")

So every permit has a point, and the system refuses a permit without one.

Permits migrated from older systems often arrive without a location. The rule should still apply from the first day to every new or changed permit; the old ones are placed as a task, not waved through. Most can be placed automatically, from their address text or from related permits at the same site (a parent or follow-up permit), with a note in each permit's history saying how. The rest go on a list for staff. Missing locations are not "how the data is". They are a defect the system of record exists to fix.

The address on a permit is still kept, but as **text, as written on the application**. Expect a fair share of it to match no address record exactly: other spellings, unit numbers, historic addresses. Text keeps that evidence without pretending it is a link.

### 7. Buildings are optional

A building ties records together: the permits that created, changed or demolished it, and the addresses that belong to it (a duplex, the units of a row-housing block). That is helpful, not essential.

Permits and addresses lie on their own points and read their parcels from location, so everything works where no building has been drawn. Outlines can be added area by area, as aerial imagery is traced, and the rest of the system works the same where they are missing. Removing a building should leave its permits and addresses in place, just without the building.

Making the richest kind of record optional keeps it from becoming a dependency for everything else.

### 8. One coordinate system, true measurements

Everything is stored, shared and accepted in the same map projection, chosen so that areas, lengths and distances are true measurements in metres, with no conversion in between.

For a city, that means a local projection suited to its area, used for every record and every exchange. Only a background map borrowed from elsewhere is converted for display; the records never are.

---

## What happens within an assessment parcel?

The assessment parcel is where most people meet land records: it is the property on the tax bill, known by its roll number. Because every record is a spatial feature and belonging is worked out from location, the system can gather everything within an assessment parcel without any record pointing to it:

- **Survey lots**: the lots, blocks and plans it covers, which make up its legal description.
- **DA parcels**: the proposed lots, if the land is being subdivided.
- **Zoning**: the zoning that applies to it.
- **Civic addresses**: the active and pending addresses inside it, with historic ones shown as history.
- **Buildings**: the buildings standing on it, and those demolished, as history.
- **Permits**: every permit whose point lies inside it, grouped the way the work happened. A permit and its follow-up permits (a building permit with its plumbing, electrical and other trade permits) form a tree, so a parcel reads as a set of projects rather than a long list of numbers.

None of this is stored on the parcel. When the parcel is subdivided or consolidated, the picture re-forms by itself from the new boundary.

Because records carry the dates they became active and historic, the parcel's story can also be read in order: when the lot was registered, when the house was built, when it gained a garage or a basement suite, when an address was assigned or decommissioned.

Seen together, these facts can be compared with what the assessment roll says about the property: its use, year built, number of dwelling units. A parcel recorded as vacant that holds a building, or a recorded year built older than the permit that created the building, stands out at once. And because the system knows which parcel a permit lies in the moment it is issued or completed, work that affects value (a new building, an addition, a demolition) can be reported to the assessment department by roll number, with nobody matching addresses by hand.

---

## An example of data validation

An assessment roll usually carries an address for each property as plain text. It may have come from the owner, from a sale document, or from an older system, and nobody has checked it against the official addresses. Because the system knows which addresses lie within each assessment parcel, that text can be checked.

**Step 1: parse the text into address parts.** "120A ELM STREET UNIT 2" becomes street number 120, suffix A, street name Elm, type Street, unit 2. Common variations are normalised along the way: "St" and "Street", upper and lower case, "Unit 2" and "#2".

**Step 2: compare the parts with the addresses within the parcel.** The candidates are not the whole city's addresses, only those inside the parcel, worked out from location. That makes the comparison small and the result meaningful: an address that matches somewhere in the city but not inside this parcel is itself a finding.

**Step 3: sort the results.** Suppose a parcel contains 118 Elm Street and 122 Elm Street, both active, and 120 Elm Street, historic since the lot was subdivided:

| Roll text | Result | What it suggests |
|---|---|---|
| 122 ELM ST | matches an active address in the parcel | confirmed |
| 120 Elm Street | matches only a historic address in the parcel | the roll still uses the address from before the subdivision |
| 122 Elm Ave | number and name match, street type differs | probably a typing error; review |
| 212 Elm St | no match in the parcel, but the address exists elsewhere | the text belongs to another property, or the roll links it to the wrong parcel |
| Lot 2 Elm | can't be parsed into a civic address | needs a person |

Only the first row passes quietly. Every other row goes on a list for the assessment department, with the reason, and nothing is changed automatically: the check proposes, people decide.

The same pattern works for any address text the city receives (permit applications, utility accounts, licences): parse it, compare it with the addresses where it claims to be, and report what doesn't fit.

---

## Takeaway

Each of the eight principles is small. Together they change what a GIS is for:

- **Every record is a spatial feature, kept in one place**, so maps, screens and reports all read the same thing.
- **Decommission, never delete**, so the past keeps its answers and any past date can be asked about.
- **Unique while active or pending**, so an address can't be duplicated, while its history can repeat.
- **Location answers what it can**, so belonging is worked out, never stale, and stored links are kept for judgement.
- **Points, not labels**, so a permit survives renaming, renumbering and subdivision without being touched.

Put together, land records stop being separate lists that refer to each other by name or number. They become one map that can say what is here, what was here, and whether what another record claims about a place is true.
