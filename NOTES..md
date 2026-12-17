MyRDB — MASTER DEVELOPMENT & LEARNING NOTES

Project: MyRDB — Custom Relational Database Management System
Language: Python
Current Development: Chapters 1–4 implementation completed; Chapter 5.1–5.4 overview/theory covered; Chapter 5.5 overview added
Documentation Type: Master Technical Documentation and Development Notes

Documentation Style: Keep topic explanations clear and concise. Use a simple inline arrow only when it genuinely helps; detailed chapter-wise flow diagrams will be prepared separately when requested.


# Chapter 1 — Project Foundation & Configuration


## 1.1 Objective

The objective of Chapter 1 is to create the basic foundation of MyRDB.

Before implementing storage, indexing, transactions, WAL, SQL processing, and other database components, MyRDB needs a centralized configuration system.

The configuration layer:

1. Defines common settings used by different database modules.
2. Provides a centralized configuration system.
3. Helps maintain consistency throughout the RDBMS.
4. Avoids repeatedly defining the same values in different files.
5. Makes the system easier to modify and maintain.
6. Provides the foundation for binary storage and other database components.

The main configuration file is:

```text
config.py
```

The configuration values defined here can be imported by other MyRDB modules.


## 1.2 Configuration

Configuration means defining common settings and constants used throughout the system.

In MyRDB, configuration is stored in:

Other modules can import these values when required.


### Why use centralized configuration?

Without centralized configuration, different modules might independently define:

This could lead to inconsistent values.

Instead:

```text
config.py
    ↓
Common Configuration
    ↓
Other MyRDB Components
```

This provides:

1. Consistency
2. Maintainability
3. Easier modification
4. Centralized control


### Example

This tells the storage engine that every MyRDB page has a fixed size of 4096 bytes.


## 1.3 Use of Configuration in MyRDB

The configuration system defines values such as:

1. Page size
2. Page/file identification
3. Storage format version
4. Database file location
5. Database file extension
6. Index file extension
7. WAL location
8. Backup location
9. Checkpoint location

These values can then be used by different components.



Database components use centralized settings rather than defining storage parameters independently.


## 1.4 PAGE_SIZE

`PAGE_SIZE` defines the size of one database page.

MyRDB uses:

```text
4096 bytes = 4 KB
```

fixed-size pages.

Database files are divided into these pages.


### Example

```text
Database File
│
├── Page 0 → 4096 bytes
├── Page 1 → 4096 bytes
├── Page 2 → 4096 bytes
└── Page 3 → 4096 bytes
```

Each page has the same fixed size.


### Why fixed-size pages?

Fixed-size pages make:

1. Disk storage easier to manage.
2. Page addressing predictable.
3. Page offsets easy to calculate.
4. Page-level reading and writing easier.

The storage engine can calculate a page's location using:

```text
Page Offset = Page ID × PAGE_SIZE
```

For example:

```text
Page ID = 2
PAGE_SIZE = 4096

Page Offset = 2 × 4096
            = 8192 bytes
```


## 1.5 PAGE_MAGIC

`PAGE_MAGIC` is a special sequence of bytes used to identify the MyRDB format.

It helps the engine determine whether a page contains data belonging to the expected MyRDB format.


### Uses

`PAGE_MAGIC` helps:

1. Identify a valid MyRDB page.
2. Detect invalid files.
3. Validate page headers.
4. Detect incompatible or unexpected data.


### Basic Checking

```text
Read Page
   ↓
Check Magic
   ↓
MYDB?
 ┌───┴───┐
Yes      No
 ↓        ↓
Valid    Error
```


### Important

`PAGE_MAGIC` is not a security feature.

It is a format-identification and validation mechanism.

```text
PAGE_MAGIC
=
"Is this a MyRDB page?"
```


## 1.6 FORMAT_VERSION

`FORMAT_VERSION` identifies the version of MyRDB's binary storage format.

The storage format defines how data is organized inside database pages and files.

If the storage format changes in a later version, the database engine needs a way to determine which format it is reading.


### Why is versioning needed?

Suppose MyRDB currently uses:

```text
MYDB + Version 1
```

and later changes its binary layout:

```text
MYDB + Version 2
```

The engine can use the version number to determine how the stored data should be interpreted.


### Example

```text
MYDB + Version 1 → Current MyRDB format
MYDB + Version 2 → Different/Future format
```

```text
PAGE_MAGIC
→ Which format?

FORMAT_VERSION
→ Which version of that format?
```


## 1.7 Data Directory

The Data Directory is the main location where MyRDB stores persistent database-related files.

In MyRDB:

Structure

```text
MyRDB/
└── data/
```

The directory provides a central location for database-related storage.

It can contain:

1. Database files
2. WAL files
3. Backup files
4. Checkpoint information


### Implementation

```text
DATA_DIR = Path("data")
```

The path is defined in `config.py`.


## 1.8 Database File Extension

The database file extension identifies MyRDB database files.

Examples

```text
students.db
college.db
company.db
```

The `.db` extension is a naming convention used to identify database storage files.


### Use

It helps MyRDB:

1. Identify database files.
2. Organize database storage.
3. Manage database file names.


### Implementation

The extension is defined in `config.py`.

Actual database file creation is handled by the storage/database components.


## 1.9 Index File Extension

The index file extension is used for persistent index files.


### Example

```text
students.idx
```


### Use

The extension can be used for storing persistent index information such as B+ Tree data.

The index storage mechanism is separate from the extension itself.

The extension simply defines the expected naming convention.


## 1.10 WAL File

WAL = Write-Ahead Log

A Write-Ahead Log stores database changes before those changes are safely written to the database pages.

Conceptually:

```text
INSERT / UPDATE / DELETE
          ↓
         WAL
          ↓
    Database Page
```


### Why WAL?

WAL is mainly associated with:

1. Crash recovery
2. Durability
3. Recovery after unexpected shutdown
4. Tracking database changes

MyRDB WAL Location

Therefore:

```text
data/
└── engine.wal
```

Important Distinction

```text
WAL ≠ Backup
```

A WAL is a recovery log.

A backup is a separate stored copy of database data.

The WAL location is configured in Chapter 1, while the actual WAL mechanism belongs to the recovery/transaction system.


## 1.11 Backup Directory

The Backup Directory is the location where database backup copies are stored.

Structure

```text
data/
└── backups/
```


### Use

A backup system can use this directory to store saved copies of database data.

This provides a location for restoration-related files.

The directory path itself is part of the project configuration.


## 1.12 Checkpoint Directory

The Checkpoint Directory stores checkpoint-related information used during database recovery.

Structure

```text
data/
└── checkpoints/
```


### Use

Checkpoints can help make crash recovery more efficient by providing a known recovery state.

The directory is configured at the foundation level.


# Chapter 1 — Implementation Summary

The configuration foundation established:

```text
PAGE_SIZE
PAGE_MAGIC
FORMAT_VERSION
DATA_DIR
DATABASE_DIR
DATABASE_EXTENSION
INDEX_EXTENSION
WAL_FILE
BACKUP_DIR
CHECKPOINT_DIR
```

Main configuration file:

The chapter established the common configuration layer required by the rest of MyRDB.

Status: ✅ Complete


# Chapter 2 — Storage & Page Management


## 2.1 Storage Layer Objective

The Storage Layer is responsible for managing how database data is stored and retrieved from disk.

The basic relationship is:

```text
Query
  ↓
Engine
  ↓
Storage Layer
  ↓
Database File
  ↓
Disk
```

The storage layer connects logical database operations to physical disk storage.


### Main Responsibilities

The storage layer is responsible for:

1. Creating database files.
2. Opening database files.
3. Reading pages.
4. Writing pages.
5. Managing page locations.
6. Managing free space.
7. Storing records.

Page-based storage provides a predictable unit for physical storage.


## 2.2 Page Structure / Page Layout

A page is a fixed-size unit of database storage.

In MyRDB:

```text
PAGE_SIZE = 4096
```

Therefore, one page initially occupies:

```text
4096 bytes
```

Basic Page Structure

```text
┌──────────────────────┐
│     Page Header      │
├──────────────────────┤
│     Record Data      │
│                      │
│     Free Space       │
├──────────────────────┤
│    Slot Directory    │
└──────────────────────┘
       4096 bytes
```


### Main Sections


### Page Header

Contains metadata about the page.


### Record Data

Contains the actual database records.


### Free Space

Contains unused space available for storing or modifying records.


### Slot Directory

Contains information required to locate records inside the page.

Record and slot management is covered in Chapter 3.


## 2.3 Page Header

The Page Header is the metadata section at the beginning of a database page.

It contains information such as:

```text
Magic
Version
Page ID
Record Count

### Free Space

```

Example Layout

```text
┌──────────────────────┐
│ Magic                │
│ Version              │
│ Page ID              │
│ Record Count         │
│ Free Space Info      │
├──────────────────────┤
│ Records              │
│ Free Space           │
├──────────────────────┤
│ Slot Directory       │
└──────────────────────┘
```


# Chapter 1 Connection

The Page Header uses the configuration values:

These values allow MyRDB to identify and validate stored pages.


## 2.4 Binary Data & struct

Database pages are ultimately stored as binary data.

A file does not directly store a Python object such as:

Instead, the values must be converted into bytes.

Python provides the `struct` module for this purpose.


### Packing

```text
Python Values
     ↓
struct.pack()
     ↓
Bytes
```


### Unpacking

```text
Bytes
  ↓
struct.unpack()
  ↓
Python Values
```

MyRDB Storage Flow

```text

### Page Header

     ↓
struct.pack()
     ↓
Binary Bytes
     ↓
Database File
```

When reading:

```text
Database File
     ↓
Binary Bytes
     ↓
struct.unpack()
     ↓
Page Header Values
```


### Important

`struct` performs conversion.

It does not itself write data to the database file.

File operations such as:

perform the actual file I/O.


## 2.5 Page Header Binary Layout

The Page Header contains five fields.

| Field        |    Size | Purpose                           |
| ------------ | ------: | --------------------------------- |
| Magic        | 4 bytes | Identifies a valid MyRDB page     |
| Version      | 2 bytes | Identifies storage format version |
| Page ID      | 4 bytes | Identifies the page               |
| Record Count | 2 bytes | Number of records                 |
| Free Space   | 4 bytes | Available space                   |

Total Header Size

```text
4 + 2 + 4 + 2 + 4
=
16 bytes
```

Therefore:

```text
PAGE_HEADER_SIZE = 16 bytes
```


### Binary Layout

```text
Byte 0–3
    ↓
Magic

Byte 4–5
    ↓
Version

Byte 6–9
    ↓
Page ID

Byte 10–11
    ↓
Record Count

Byte 12–15
    ↓

### Free Space

```


### Remaining Page Space

Since the page is 4096 bytes:

```text
4096 - 16 = 4080 bytes
```

These remaining bytes are available for the rest of the page layout.


## 2.6 Field Sizes & Struct Format

Python's `struct` module uses format codes to describe binary fields.

Struct Format Codes

| Code | Meaning                |    Size |
| ---- | ---------------------- | ------: |
| `4s` | 4-byte bytes field     | 4 bytes |
| `H`  | Unsigned short integer | 2 bytes |
| `I`  | Unsigned integer       | 4 bytes |

Therefore, the Page Header can be represented as:

```text
4s H I H I
```

Combined:

```text
"<4sHIHI"
```


### Meaning

```text
4s → Magic
H  → Version
I  → Page ID
H  → Record Count
I  → Free Space
```


### Example

The values represent:

```text
Magic        = MYDB
Version      = 1
Page ID      = 5
Record Count = 3
Free Space   = 2000
```

These values are converted into a fixed binary representation.


### Important

```text
struct.pack()
Python values → bytes
```

and:

```text
struct.unpack()
bytes → Python values
```

Again:

```text
struct → conversion
File I/O → actual file access
```


## 2.7 Byte Order / Endianness

New Concept

Endianness means the order in which multiple bytes of a value are stored.

When MyRDB converts values such as:

1. Page ID
2. Version
3. Record Count
4. Free Space

into bytes, the byte order must be defined.

There are two common byte orders.


### Little-Endian

The least significant byte is stored first.

Example:

```text
Number = 0x12345678
```

Little-Endian representation:

```text
78 56 34 12
```


### Big-Endian

The most significant byte is stored first.

Big-Endian representation:

```text
12 34 56 78
```


### Why Does MyRDB Need Endianness?

MyRDB stores pages as binary data.

Therefore, the database format must define how multi-byte numbers are represented.

A fixed byte order ensures predictable interpretation of the binary format.


### MyRDB Choice

MyRDB uses:

```text

### Little-Endian

```

Therefore, the struct format becomes:

The `<` specifies Little-Endian.


## 2.8 Page Header Implementation Design

The Page Header is represented using a Python class.

The class contains:

```text
magic
version
page_id
record_count
free_space
```


### Packing

```text
PageHeader Object
       ↓
struct.pack()
       ↓
16 Bytes
       ↓
Database Page
```


### Unpacking

```text
16 Bytes
    ↓
struct.unpack()
    ↓
PageHeader Object
```

The implementation is contained in:

```text
storage/page_engine.py
```

The header therefore acts as the metadata layer for each physical page.


## 2.9 Page Creation & Initialization

Page initialization means preparing a new empty page for database use.

MyRDB creates pages of:

Every new page contains a Page Header.


### Initial Values

```text
record_count = 0
```

The page initially contains no active records.

The page also receives a `page_id` that identifies it.



This creates the physical foundation on which records can later be stored.


## 2.10 Page Read / Write

File I/O means reading data from and writing data to a file.

MyRDB uses binary file operations to access `.db` files.

Important Operations

`write()`

Stores page bytes in the database file.

`read()`

Retrieves page bytes from the database file.

`seek()`

Moves to a specific position in the file.


### Page Offset

Because pages have fixed size, the position of a page can be calculated.


### Example

```text
Page ID = 2
Page Size = 4096

Offset = 2 × 4096
       = 8192 bytes
```

Therefore, Page 2 begins at byte 8192 of the database file.


### Important Difference

```text
struct
    ↓
Python values ↔ bytes
```

while:

```text
File I/O
    ↓
bytes ↔ disk file
```

Both are required for binary database storage.


## 2.11 Page Validation

Page Validation checks whether a page is a valid MyRDB page.

Validation helps detect:

1. Corrupted pages
2. Invalid pages
3. Incorrect page format
4. Wrong page IDs
5. Unsupported versions


### Main Checks

| Check     | Expected          |
| --------- | ----------------- |
| Page Size | 4096 bytes        |
| Magic     | `MYDB`            |
| Version   | Supported version |
| Page ID   | Requested page ID |


If a validation check fails, MyRDB generates an appropriate error.


## 2.12 Page Testing

Testing verifies that the storage system behaves correctly.


### Page Creation Test

Verify:

1. Page is created.
2. Page size is 4096 bytes.


### Header Test

Verify:

1. Magic
2. Version
3. Page ID
4. Record Count
5. Free Space


### Pack/Unpack Test

```text
Python Values
     ↓
Pack
     ↓
Bytes
     ↓
Unpack
     ↓
Original Values
```

The result should match the original values.

Read/Write Test

```text
Write Page
    ↓
Read Page
    ↓
Compare
```

The page read from disk should contain the expected data.

Validation Test

Test:

1. Valid pages
2. Invalid magic
3. Invalid version
4. Invalid size
5. Invalid page ID

Error Test

Invalid data is intentionally provided to verify that MyRDB generates the expected error.

```text
Create Page
     ↓
Create Header
     ↓
Pack Header
     ↓
Write to .db
     ↓
Read from .db
     ↓
Unpack Header
     ↓
Validate Page
     ↓
Compare Results
     ↓
PASS ✓
```


# Chapter 2 — Implementation Result

The page engine successfully established:

1. Fixed-size 4096-byte pages
2. Page Header
3. Binary serialization
4. Binary deserialization
5. Page creation
6. Page read/write
7. Page offset calculation
8. Page validation
9. Corruption detection

Important Fix

During testing, an issue was found in `PageHeader.unpack()`.

The initial implementation recreated default values instead of preserving the actual stored `magic` and `version`.

The implementation was corrected so the values read from disk are preserved.

This ensures loaded metadata reflects the values actually stored on disk.

Status: ✅ Complete


# Chapter 3 — Record & Slot Management


# Chapter 2 established page-level storage.


# Chapter 3 moves from:

```text
"I can store pages."
```

to:

```text
"I can store actual records inside pages."
```


## 3.1 Record Storage Objective

What is a Record?

A record is a complete set of related data representing one row of a table.

Example:

```text
Students

ID      Name       Age
101     Aman       20
```

The following:

```text
101, Aman, 20
```

is one record.

Why Is Record Storage Needed?


# Chapter 2 focused on pages.

However, a page itself is not a database row.

A page is a physical storage unit.


# Chapter 3 introduces the mechanism required to store actual database records inside those pages.

Record vs Page

| Record                   | Page                               |
| ------------------------ | ---------------------------------- |
| Represents a logical row | Represents a physical storage unit |
| Contains field values    | Contains records and metadata      |
| Example: `101, Aman, 20` | Example: 4096-byte page            |
| Logical concept          | Physical storage concept           |

Record Identification

A record will be physically referenced using:

```text
Page ID + Slot ID
```

The Slot Directory maps the Slot ID to the physical location of the record.


Small Example

This represents a logical record.

It is not yet physically stored inside a page.


## 3.2 Record Structure

What is Record Structure?

Record Structure defines how the fields of a record are organized and represented.

Example:

```text
Student Record
├── ID
├── Name
└── Age
```

For:

the fields are:

```text
ID   → 101
Name → Aman
Age  → 20
```

Why Is Record Structure Needed?

MyRDB needs to know:

1. Which fields belong to the record.
2. What value each field contains.
3. What data type each field has.
4. How the record should be serialized.
5. How the record should be reconstructed after reading.

Record Structure vs Record Storage

These are different concepts.

Record Structure

```text
ID = 101
Name = Aman
Age = 20
```

This describes the content of the record.

Record Storage

```text
Page ID = 0
Slot ID = 1
Offset = 120
Length = 15
```

This describes where the record is physically stored.

Therefore:

```text
Record Structure
→ What the record contains

Record Storage
→ How and where it is stored
```


Small Example

Output:

```text
Aman
```


## 3.3 Record Serialization

What is Serialization?

Serialization is the process of converting a logical record into a byte representation that can be stored on disk.



Why Is Serialization Needed?

A database file stores binary data.

A Python dictionary such as:

cannot simply be written to the binary page in its Python-object form.

Therefore, MyRDB converts the record into bytes.

Simple Example

Output:

```text
b'101,Aman,20'
```

The string has been converted into bytes.


### Deserialization

The reverse process is called deserialization.

```text
Bytes
  ↓

### Deserialization

  ↓
Logical Record
```

Example:

Output:

```text
101,Aman,20
```


# Chapter 2 Connection

Serialization was already introduced in Chapter 2.


# Chapter 2

```text

### Page Header

      ↓
Bytes
```


# Chapter 3

```text
Record
      ↓
Bytes
```

Therefore:

| Chapter   | Serialization       |
| --------- | ------------------- |
| Chapter 2 | Page Header → Bytes |
| Chapter 3 | Record → Bytes      |

Important Note

The `"101,Aman,20"` example is only a simple learning example.

A complete database record format needs a structured binary representation capable of handling:

1. Different data types
2. Variable-length values
3. Correct reconstruction
4. Record boundaries

The current implementation provides the foundation for this concept.


## 3.4 Slot Directory

A Slot Directory stores the location information needed to find records inside a page. Each slot entry maps a page-local Slot ID to a record's offset and length.


### Example

```text
Slot 0 → Offset 100, Length 20
Slot 1 → Offset 120, Length 25
Slot 2 → Offset 145, Length 18
```

Records can have different serialized sizes, so the engine needs their exact starting positions and lengths rather than assuming every record occupies the same amount of space.

A slot entry contains or represents:
- Slot ID: identifies the entry within the page.
- Offset: the starting byte position of the record inside the page.
- Length: the number of bytes occupied by the record.

If Slot 1 stores offset 120 and length 25, the record begins at byte 120 and occupies 25 bytes. The engine uses the slot entry to read those bytes and then deserialize them into a logical record.

Record-location flow: Page ID → Slot ID → Slot entry → Offset and Length → Record Bytes → Deserialization → Logical Record.

The Slot Directory is separate from the record data itself: it tells the engine where the bytes are, not what the record's field values mean.


## 3.5 Slot ID

A Slot ID identifies a record's slot within a particular page. It is an internal storage identifier, not the record's Primary Key.

Example: Student ID 101 may be stored in Slot 0. The user-facing ID identifies the logical row, while the Slot ID helps the storage engine locate its slot entry.

Slot IDs are page-local. Page 0, Slot 1 and Page 1, Slot 1 may refer to different records. A physical reference therefore needs both Page ID and Slot ID.

Slot Behavior During DELETE

Before deletion, slots might refer to Records A, B, and C at Slot IDs 0, 1, and 2. After deleting B, Slot 1 is marked deleted or free while Slot 2 remains in place. The engine does not automatically shift C into Slot 1, because shifting slots could change existing internal references. A deleted slot may be reused later if the implementation safely supports reuse.

Key relationship: Page ID → Slot ID → Slot Entry → Offset and Length → Record Bytes.

A Slot ID identifies the page-local slot; its slot entry supplies the physical location details.


## 3.6 Record Offset & Length

Offset is the starting byte position of a record inside its page. Length is the number of bytes occupied by that record.

Example: Offset 100 and Length 20 means start at byte 100 and read 20 bytes, covering byte positions 100–119.

Page Offset vs Record Offset

- Page Offset: where the page starts in the database file.
- Record Offset: where the record starts inside the page.
- Length: how many record bytes to read.

For a 4096-byte page, Page 5 starts at 5 × 4096 = 20480 bytes. If the record offset is 100, its absolute file position is 20480 + 100 = 20580 bytes.

The physical location flow is Page ID → page offset in file → Slot ID → slot entry → record offset and length → record bytes. Offset answers “where do I start?”; length answers “how many bytes do I read?”


## 3.7 Free Space Management

Free Space is the unused space available inside a page for storing records.

MyRDB must check free space before inserting or updating a record.

Required Space

Required space includes:

```text
Record Size
+
Slot Entry Size
```

Therefore:

```text
Required Space
=
Record Size + Slot Entry Size
```


### Example

Suppose:

```text
Free Space = 500 bytes
Record     = 100 bytes
Slot Entry = 8 bytes
```

Then:

```text
Required = 100 + 8
         = 108 bytes
```

Since:

```text
500 ≥ 108
```

the record fits.

If Space Is Insufficient

Suppose:

```text
Free Space = 10 bytes
Required   = 23 bytes
```

The record does not fit.

The storage system can then look for another page.

```text
Page 0
   ↓
Not enough space
   ↓
Find/Create another page
```

Free Space Changes

INSERT

```text
Free Space decreases
```

DELETE

```text
Free Space can become reusable
```

UPDATE

Free space may:

1. Increase
2. Decrease
3. Remain approximately similar

depending on the new serialized record size.


Free-space management therefore determines whether a page can accommodate a record operation.


## 3.8 Record Insert

Record Insert stores a new logical record inside a page. A future SQL INSERT request must be parsed and converted into a record before physical storage.


The engine checks whether the page has enough free space for the serialized record, slot entry, and applicable overhead. For example, a 15-byte record with an 8-byte slot entry needs at least 23 bytes of usable space. If the record begins at offset 100 and occupies 11 bytes, its slot entry records offset 100 and length 11.

If the current page cannot fit the record, the storage system must look for another suitable page or allocate a new one. Chapter 4 develops this multi-page coordination. Page metadata must reflect the insert, including the active record count, slot information, and free space.

The current record encoding is a simple learning format and is not yet a robust general-purpose binary record format.


## 3.9 Record Read

Record Read retrieves an existing record using its physical location and reconstructs the logical values.


For example, if a slot contains offset 100 and length 15, the engine reads 15 bytes starting at byte 100. In a byte array, the same range is selected from offset through offset + length, excluding the ending index.

Deserialization reverses the record serialization process. INSERT converts a logical record into bytes for storage; READ retrieves those bytes and converts them back into a logical record. The slot directory provides the location, while the record format determines how the bytes are interpreted.


## 3.10 Record Update

Record Update modifies an existing stored record. A request such as changing a student's age requires the engine to locate the row, read it, modify its values, serialize the updated record, and store the result.


Updates are more complicated than reads because the serialized size may change. If the new record fits in the existing allocation, it may be updated in place. If it is larger and cannot fit, the engine must find suitable space, store the new bytes, and update the slot entry to the new offset and length. The slot ID can continue identifying the same slot while its location information changes.

An UPDATE therefore does not guarantee that the same physical bytes are overwritten. The safe approach depends on record size, free space, and the storage design.


## 3.11 Record Delete

Record Delete makes an existing record inactive and allows its storage to become reusable. The engine locates the record through its page and slot, marks it deleted, updates the slot state and page metadata, and maintains free-space information.


Slot Behavior

If Slots 0, 1, and 2 refer to Records A, B, and C, deleting B generally marks Slot 1 deleted or free without moving C from Slot 2. Stable slot positions help preserve internal references. A later insert may reuse a deleted slot if the implementation supports it safely.

Logical Deletion vs Physical Erasure

Logical deletion means the record is no longer active or visible. Physical erasure means overwriting or removing the bytes themselves. These are different operations: a deleted record's old bytes do not necessarily need to be erased immediately, provided the engine no longer treats them as an active record.

Free-space accounting is not always as simple as adding the deleted record's length. Slot-directory space, fragmentation, and record layout also affect reusable space. MyRDB must keep record state, slot state, and page metadata consistent.


## 3.12 Testing & Final Implementation

The final Chapter 3 implementation was tested using a complete record lifecycle.


Tested Operations

Record Serialization

Record values were converted into stored bytes and reconstructed.

Record Insert

Multiple records were inserted into the page.

Record Read

Inserted records were successfully retrieved.

Record Update

One existing record was modified and read again.

Record Delete

A record was deleted and the deleted-record behavior was verified.

New Record

A new record was inserted after deletion.


### Page Validation

The page remained valid after CRUD operations.

Actual Test Result

```text
=== MyRDB Chapter 3 Test ===

Initial Free Space:
4080

Inserted Slots:
0 1 2

Record Count:
3

Read Records:
Record(['101', 'Aman', '20'])
Record(['102', 'Ravi', '21'])
Record(['103', 'Rahul', '22'])

After Update:
Record(['102', 'Ravi', '25'])

After Delete:
Record Count: 2
Read deleted record: Record has been deleted

New Record Slot:
3

New Record:
Record(['104', 'Neha', '23'])

Page Validation:
True

Final Free Space:
4019

=== Chapter 3 Test Complete ===
```

Result

```text
INSERT     → PASS
READ       → PASS
UPDATE     → PASS
DELETE     → PASS
NEW INSERT → PASS
VALIDATION → PASS
```


# Chapter 3 — Implementation Result

The Chapter 3 implementation added:

```text
Record
Slot Management
Free Space Management
Insert
Read
Update
Delete
```

The main implementation file is:

The page engine now has a record-level storage foundation.

Status: ✅ Complete


# Chapter 3 status remains complete at the learning-roadmap level.

# MyRDB — Current Development State

## Learning Chapter Status

| Chapter | Area | Current status |
|---|---|---|
| Chapter 1 | Project Foundation & Configuration | Complete |
| Chapter 2 | Storage & Page Management | Complete |
| Chapter 3 | Record & Slot Management | Complete |
| Chapter 4 | Storage Engine & Database Management | Complete |
| Chapter 5 | SQL Engine & Indexing | In progress; overview/theory covered through 5.5 |
| Chapter 6 | Transactions, Concurrency & Recovery | Not started |
| Chapter 7 | Advanced RDBMS Features & Final Integration | Not started |

## Chapter 4 — Verified Implementation Summary

The Chapter 4 implementation includes persistent page loading and slot reconstruction, Page Manager coordination, automatic page allocation, multi-page INSERT/READ/UPDATE/DELETE, record relocation when an updated record no longer fits, free-space tracking, record compaction, empty-page reuse, and validation after reload.

Testing recorded for Chapter 4:
- Storage engine tests: 8 passed.
- Free-space management tests: 7 passed.
- Page reuse tests: 7 passed.
- Record compaction tests: 6 passed.
- Page Manager self-test and stress testing also completed.

Implementation boundaries:
- The free-space map and reusable-page set are reconstructed in memory from database pages after reload; they are not separate persisted indexes.
- Free-space selection scans tracked pages; it is not an indexed free-space search structure.
- WAL-based crash atomicity, transactions, and concurrency controls belong to later chapters and are not implied by page persistence alone.

## Chapter 5 — Current Learning Position

Topics 5.1–5.4 have been covered conceptually. Topic 5.2 is included below to fill the missing section in the earlier notes. Topic 5.5 is included as an overview; detailed teaching and implementation will follow separately.


# Chapter 4 — Storage Engine & Database Management

Chapter Objective


# Chapter 4 connects the page-level and record-level foundations developed in Chapters 2 and 3 into a broader storage system.

The goal is to move from working with an individual page to managing operations across multiple pages and database files.


# Chapter 4 Architecture — Target Design

```text
Database Manager
        ↓
Table Manager
        ↓
Storage Engine / Page Manager
        ↓
Pages and Records
        ↓
Database Files on Disk
```

Important: This is the intended architecture. The complete Database Manager, Table Manager, and Storage Engine have not yet been implemented.


## 4.1 Storage Engine Objective

A Storage Engine coordinates how database data is stored, accessed, modified, and maintained in physical storage. It connects page-level and record-level operations into a broader storage system.

Why MyRDB Needs It


# Chapter 2 established page creation, reading, writing, and validation. Chapter 3 added record insertion, reading, updating, and deletion within a page. When records span many pages, a higher-level component must choose pages, coordinate operations, and work with database files.


Responsibilities

1. Coordinate page and record operations across storage.
2. Work with the page-management layer to select or allocate pages.
3. Coordinate access to database files.
4. Provide a foundation for later persistence, indexing, and recovery integration.

Component Differences

- Page: physical storage unit containing metadata and stored data.
- Record management: performs record-level operations within a page.
- Page Manager: locates, tracks, and allocates pages.
- Storage Engine: coordinates broader storage operations across these components.


### MyRDB Connection

The existing configuration defines 4096-byte pages. The Storage Engine is now implemented through three coordinated components: Database Manager, Table Manager, and Storage Engine Facade. These components connect database and table management with the existing Page Manager and binary page storage.


## 4.2 Multiple Page Management

Multiple Page Management means tracking and coordinating the pages belonging to a database file. A single 4096-byte page cannot hold unlimited records, so the engine must find a suitable page for each insert.

Why It Is Needed

For every new record, MyRDB needs to determine which pages belong to the database, whether an existing page has enough free space, and whether a new page must be allocated. Required space includes serialized record bytes, the slot-directory entry, and any other applicable overhead.


### Example

| Page ID | Free space | Required space | Suitable? |
|---:|---:|---:|---|
| 0 | 100 bytes | 200 bytes | No |
| 1 | 500 bytes | 200 bytes | Yes |
| 2 | 250 bytes | 200 bytes | Yes |

If pages are checked in order, Page 1 is selected because it is the first page with sufficient space. If no existing page fits, the system must find or allocate another page.


Page Location

Page size is fixed at 4096 bytes, so a page's starting file position is Page ID × 4096. Thus, Page 0 starts at byte 0, Page 1 at 4096, Page 2 at 8192, and Page 3 at 12288. If a record starts at offset 100 inside Page 2, its absolute file position is 8192 + 100 = 8292 bytes.

The page offset identifies where the page begins in the database file; the record offset identifies where a record begins inside that page.

MyRDB implements multi-page coordination through PageManager. It tracks page IDs, allocates new pages, selects pages with sufficient free space, and reconstructs page metadata when an existing database file is reopened. The free-space map and reusable-page tracking are rebuilt in memory from the stored pages rather than maintained as separate persistent indexes.

## 4.3 Page Allocation and the Page Manager

Page allocation assigns a page-sized region of database storage so that data can be stored in it. MyRDB uses fixed-size pages of 4096 bytes. If no existing page has enough usable space for a record and its slot entry, the system may need to allocate another page. This does not mean reserving 4096 bytes of RAM permanently; memory buffers may be used temporarily while reading or writing a page.

Page Manager Responsibilities

1. Track pages belonging to a database file.
2. Find an existing page with enough free space.
3. Assign an ID to a newly allocated page.
4. Initialize a new page with a valid header and metadata.
5. Coordinate page reads and writes.
6. Help maintain consistent page metadata.

MyRDB implements these responsibilities in storage/page_manager.py. PageManager tracks existing pages, selects suitable pages, allocates and initializes new pages, coordinates page reads and writes, and maintains free-space and reusable-page metadata.


New Page Initialization — Planned Steps

1. Determine the next available page ID using a reliable strategy.
2. Calculate the page's position in the database file.
3. Initialize a 4096-byte page buffer.
4. Create a valid page header with the page ID and appropriate metadata.
5. Write the initialized page to the database file.
6. Make the page available for record operations.

Page ID Assignment

For a simple file with sequential IDs, the next ID may equal the existing page count; for example, IDs 0, 1, and 2 would be followed by 3. This is only a basic strategy. If pages can be deleted, reused, or allocated concurrently, counting pages may not identify a safe available ID. A robust allocator must track page usage reliably.

Page ID and File Position

The page ID identifies a page logically. Its starting file position is Page ID × 4096. Page 2 therefore starts at byte 8192; a record at offset 100 within it starts at absolute byte 8292.

Teaching Example and Limitations

A simple simulation can track each page ID and its available space, select the first suitable page, or assign a new ID when no page fits. Such a simulation only changes in-memory data: it does not create a real page, write a valid header, save the page to disk, or provide persistent page tracking. A simple maximum-ID-plus-one strategy also does not handle all deletion, reuse, or concurrency cases.

Persistence Requirement

When a database file is reopened, MyRDB must be able to discover existing pages and reconstruct the metadata needed to manage them. Persistent page tracking and disk-backed allocation have not yet been implemented or tested. Page allocation alone also does not provide transaction safety, crash recovery, or safe concurrent allocation; those require separate mechanisms.

Page Selection vs Page Allocation

- Page selection means choosing an already existing page that has sufficient usable space.
- Page allocation means assigning a new page when existing pages cannot satisfy the request.
- Page initialization prepares the new page's fixed-size buffer and header so it follows MyRDB's storage format.
- Page persistence means writing the page to the database file and being able to recognize it after reopening the database.

These are related but separate steps. A system can simulate page selection in memory without actually allocating or persisting a page. A complete implementation must coordinate all steps and handle failures without leaving the database's page metadata inconsistent.

Page Allocation Design Considerations

1. Page IDs must be unique within the relevant database file and must not accidentally point to an already used page.
2. A page must have the expected size, magic value, format version, and page ID in its header.
3. Free-space calculations must account for the page header, record bytes, slot entries, and the current layout.
4. The system must distinguish an unused page from a page that exists but has no room for the requested record.
5. After writing a page, the engine must maintain enough information to find that page during later reads and after a restart.
6. If multiple operations can allocate pages at the same time, allocation must be coordinated to avoid assigning the same page ID twice.

These are design requirements to verify during implementation, not features already proven by the current tests.

----------

## 4.4 Database files & Persistent page Storage

1. Database File
A database file (.db) stores database pages on a storage device. Multiple fixed-size pages can be stored in a single file.

Example: college.db
2. Persistent Page Storage
Persistent storage means saving page data to non-volatile storage so that it remains available after the application closes or the system restarts.
- MyRDB page size: 4096 bytes (4 KB).
- Each page contains a header, slot-directory information, and record data.
- Page offset = Page ID × PAGE_SIZE.
3. Writing Pages to a File
The basic process is:
Create Page in Memory
        ↓
Serialize Data into Bytes
        ↓
Write Page to .db File
        ↓
Data Stored on Disk

- wb: Opens a file for writing and truncates existing contents.
- r+b: Reads and writes an existing file without truncating it.
4. Crash and Power Failure
- Data safely persisted to storage normally survives a crash.
- Data present only in RAM may be lost.
- A crash during writing may leave incomplete or corrupted data.
- file.flush() sends buffered data to the operating system.
- os.fsync() requests synchronization of file data and metadata to storage.
5. WAL and Crash Recovery
Write-Ahead Logging (WAL) records changes before corresponding database pages are written, enabling recovery after interrupted operations.
Write WAL → Persist Log → Update Page → Recover After Crash

MyRDB Implementation Status
Page-level reading and writing exist from earlier chapters. However, complete page-metadata reconstruction, WAL, and crash recovery still require implementation and testing.

Key difference: The database file stores pages; persistent storage preserves saved data; WAL helps recover a consistent state after a crash.
------------
## 4.5 Database and Table Management

 Database: A logical collection that organizes tables.
 Table: Stores related records in rows and columns.

 Why MyRDB needs management:

- Identify databases and tables.
- Maintain table structure and data types.
- Map table names to their storage files.
- Handle nonexistent databases or tables.

 SELECT flow: Database/Table identification → Locate storage file → Read pages → Return records.

Key point: Database and table management connects logical SQL names to physical storage. Full implementation is still pending.
--------------
### 4.6 Finding a Page with Free Space

Finding a page with free space means identifying an existing database page that has enough usable space to store a new record and its slot-directory entry.

MyRDB checks the available free space of existing pages and compares it with the required space. If a suitable page is found, the record is inserted there. If no page has sufficient space, a new page may need to be allocated.


MyRDB status: Automatic free-space searching across multiple pages still needs implementation and testing.
---------------------

## 4.7 Insert Across Multiple Pages

Meaning: Inserting records into different pages of a table when the current page does not have enough free space.
Why is it needed?
MyRDB uses fixed-size pages of 4096 bytes. When a page becomes full, the engine must find another suitable page or allocate a new one.
Working
INSERT Request
      ↓
Find Page with Free Space
      ↓
Space Available?
   /       \
 Yes        No
  ↓          ↓
Insert    Check Next Page
Record       ↓
          No Page Fits?
              ↓
         Allocate New Page
              ↓
         Insert Record


### Example

Page ID	Free space
0	100 bytes
1	50 bytes
2	300 bytes

If a record requires 200 bytes, MyRDB selects Page 2.

### MyRDB Connection

This topic combines page management, free-space searching, page allocation, and record insertion to store records across multiple pages.

## 4.8 Read Record Across Pages

Meaning: Reading records from multiple pages when a table's data is distributed across different database pages.

### Why is it needed?

A table may contain more records than one 4096-byte page can store. Therefore, MyRDB must read records from multiple pages.

### Working

```
SELECT Request
      ↓
Identify Table
      ↓
Access Table Pages
      ↓
Read Records from Each Page
      ↓
Return Results
```

### Example

| Page ID | Records      |
| ------- | ------------ |
| 0       | Aman, Ravi   |
| 1       | Neha, Rahul  |
| 2       | Priya, Karan |

```
SELECT * FROM students;
```

MyRDB reads records from all three pages and return the records.

------------------
## 4.9 Update Record Across Pages

Meaning: Updating a record stored on any page of a table.

Why is it needed?

Records may be distributed across multiple pages. MyRDB must locate the correct record before modifying it.

### Working

```
UPDATE Request
      ↓
Identify Table
      ↓
Find Target Record
      ↓
Update Record
      ↓
Save Page Changes
```

### Example

```
UPDATE students
SET age = 22
WHERE name = 'Ravi';
```

If Ravi's record is on Page 1, MyRDB locates Page 1 and updates his age.
----------------------
## 4.10 Delete Record Across Pages

Meaning: Deleting a record stored on any page of a table.

Why is it needed?

Records may exist on different pages. MyRDB must locate the target record before deleting it.

### Working

```
DELETE Request
      ↓
Identify Table
      ↓
Find Target Record
      ↓
Mark Record as Deleted
      ↓
Update Page Metadata
```

### Example

```
DELETE FROM students
WHERE name = 'Ravi';
```

If Ravi's record is on Page 1, MyRDB locates that page and deletes the record.
-----------------------

## 4.11 Page Persistence

Meaning: Page persistence means saving database pages permanently to non-volatile storage so that their data remains available after the application closes or the system restarts.

Why is it needed?

Data stored only in RAM may be lost when the application or system stops. Persistent storage helps preserve saved database records.
Working
Page in Memory (RAM)
        ↓
Write Page to .db File
        ↓
Flush File Buffer
        ↓
os.fsync()
        ↓
Data Persisted to Storage


### Example

MyRDB uses 4096-byte pages. When Page 0 is successfully persisted in students.db, its saved contents can be read again after restarting the application.

Important: file.flush() and os.fsync() help ensure data reaches storage, but crash-safe database recovery also requires mechanisms such as WAL.
-----------------


## 5.1 – DBMS Query Processing Architecture (SQL Engine Architecture)

The SQL Engine is responsible for processing SQL queries and coordinating their execution inside a DBMS.

For example:
SELECT name
FROM students
WHERE id = 10;

When this query is submitted, the DBMS doesn't directly search the database. It passes through multiple processing stages.
1. Main Components of SQL Engine
SQL Query

Parser

Semantic Analyzer

Query Optimizer

Query Executor

Storage Engine

Result

Component	Responsibility
Parser	Checks SQL syntax and creates a structured representation.
Semantic Analyzer	Validates tables, columns and data types.
Query Optimizer	Selects an efficient execution strategy.
Query Executor	Executes the selected operations.
Storage Engine	Reads and manages database records and pages.

2. Internal Working
Consider:
SELECT name FROM students WHERE id = 10;

The processing happens as follows:
1. Parser: Identifies SELECT, FROM, WHERE and their associated values.
2. Semantic Analyzer: Checks whether students and name exist.
3. Optimizer: Decides whether to use an index or scan the table.
4. Executor: Performs the required operations.
5. Storage Engine: Retrieves the matching record.
6. Result: Returns the name to the user.
3. Connection with MySQL
MySQL separates SQL query processing from storage-engine responsibilities.
- MySQL SQL layer handles parsing, validation, optimization and query execution coordination.
- InnoDB handles storage, indexes, pages, transactions and recovery.
This separation allows MySQL to work with different storage engines.
4. Connection with MyRDB
We already developed the storage foundation in Chapters 1–4.

Our planned architecture:
CLI / Workbench

SQL Engine

Parser → Validator → Optimizer → Executor

Storage Engine

PageManager → Page → Records

Binary Database Files

We will gradually implement the SQL components and connect them to the existing storage engine. No existing storage code needs to be rewritten unnecessarily.
5. Important Differences
SQL Engine	Storage Engine
Processes SQL queries	Manages stored data
Understands SQL	Understands pages and records
Creates execution plans	Performs physical data access
Coordinates query execution	Handles storage operations
-----


# CHAPTER 5-SQL ENGINE AND indexing


## 5.2 – Database Catalog, Metadata & Table Management

### 1. Database Catalog

A **database catalog** (also called a data dictionary) is the system's organized collection of metadata. Metadata means information that describes database objects rather than the user records stored in them.

A catalog can describe:
- Database and table names.
- Column names, positions and data types.
- Primary-key and foreign-key definitions.
- Constraints and indexes.
- Other properties required to interpret and manage database objects.

### 2. Metadata

Metadata is data about the structure and properties of other data.

Example: for a `students` table, the student rows are user data, while the table name, column names, data types and constraints are metadata.

| User data | Metadata |
|---|---|
| `101, "Aman", 20` | Table name: `students` |
| `102, "Ravi", 21` | Columns: `id`, `name`, `age` |
| Actual row values | Types: `INT`, `VARCHAR`, `INT` |

### 3. Why a Catalog Is Needed

When a query refers to a table or column, the SQL engine needs to check whether that object exists and understand its definition.

For example, before processing `SELECT age FROM students`, the engine needs to know:
- Does the `students` table exist?
- Does the `age` column exist?
- What is the column's data type?
- Are there constraints or indexes relevant to the operation?

### 4. Table Management

Table management handles the logical definitions and lifecycle of tables.

Common operations include:
- `CREATE TABLE` — define a new table and its columns.
- `DROP TABLE` — remove a table definition and its associated data, subject to implementation rules.
- `ALTER TABLE` — change a table definition.
- `DESCRIBE` — display a table's structure.

These are SQL-level operations. Their complete implementation in MyRDB is a later development task; this section explains the metadata responsibilities they require.

### 5. Example Table Definition

```sql
CREATE TABLE students (
    id INT PRIMARY KEY,
    name VARCHAR(50),
    age INT
);
```

A catalog entry for this table would need to describe the table name and each column's name, type, order and constraints. The actual student rows are stored separately in the table's data pages.

### 6. Catalog and Storage Are Different

| Catalog / Metadata | Table Data |
|---|---|
| Describes the table structure | Contains actual rows |
| Stores column names and types | Stores values such as `101`, `Aman`, `20` |
| Used for validation and interpretation | Used to answer data queries |
| Logical description | Stored record contents |

### 7. Query Processing Connection


### 8. MyRDB Connection

The planned MyRDB catalog must connect logical table names and schemas to the physical storage used by the engine.


The catalog and full table-management layer are not claimed as implemented merely because Chapter 4 can store pages and records. They must be designed and integrated with the SQL engine.

**Key takeaway:** The catalog tells MyRDB what a table is; the storage engine manages where its records are stored.

## 5.3 – Schema, Data Types & Record Representation

1. Schema
Definition: A schema defines the structure of a database, including its tables, columns, data types and constraints.

Example:
CREATE TABLE students (
    id INT,
    name VARCHAR(50),
    age INT
);

Here, students is the table, and id, name, and age define its schema.
2. Data Types
Definition: A data type specifies what kind of value a column can store.

Example:
id INT = 101
name VARCHAR(50) = "Kaushik"
marks FLOAT = 85.5

- INT stores integers.
- VARCHAR stores variable-length text.
- FLOAT stores decimal values.
3. Record Representation
Definition: Record representation describes how a database row is organized internally for storage.

Example:
Student Record:
id   = 101
name = "Kaushik"
age  = 21

This is a logical record. MyRDB must convert it into bytes before storing it in a database page.
4. Serialization and Deserialization
Serialization: Converting a structured record into bytes.

Deserialization: Converting those bytes back into the original record.
Python Record → Serialization → Bytes
Bytes → Deserialization → Python Record

5. Fixed-Length Records
Definition: A fixed-length record occupies a predetermined amount of storage.

Example:
Field	Size
ID	4 bytes
Age	4 bytes
Code	10 bytes
Total	18 bytes

Every record occupies 18 bytes in this simplified example.
6. Variable-Length Records
Definition: A variable-length record occupies storage according to the actual size of its values.

Example:
101, "Ram"
102, "Kaushik Dubey"
103, "A"

The name field requires different storage for each record.

Why useful? It avoids reserving unnecessary space for short values, but requires additional length or offset information.
7. MyRDB Connection
Our intended storage sequence: Schema → Data type validation → Record representation → Serialization.

### Serialization

   ↓
Bytes
   ↓
4 KB Page
   ↓
Binary Database File

Remember: Chapter 4 implemented page and record storage. Chapter 5 will connect that storage layer with SQL schemas and data types.

## 5.4 – Record Identification, Physical vs Logical Addressing

### 1. Record Identifier (RID)

**Definition:** A Record Identifier (RID) is a reference used by a database engine to locate a particular record in storage.

In the current MyRDB storage design, a record can be located using a page ID and slot ID:

```text
(page_id, slot_id)
```

Example:

```text
Record: Student 101
Page ID: 5
Slot ID: 2
RID = (5, 2)
```

This means the record is stored on page 5, in slot 2.

### 2. Physical Addressing

**Definition:** Physical addressing identifies a record by its current storage location, such as its page and slot.

```text
Database File
    |
    └── Page 5
          ├── Slot 0 → Record A
          ├── Slot 1 → Record B
          └── Slot 2 → Record C
```

A physical address is straightforward to use, but it can change when a record is moved.

### 3. Logical Addressing

**Definition:** Logical addressing identifies a record independently of its current physical storage location.

```text
Logical Record ID: 1001
          |
          ↓
Location Mapping
          |
          ↓
Page 5, Slot 2
```

If the record moves, its logical ID can remain the same while its physical-location mapping is updated.

### 4. Physical vs Logical Addressing

| Physical address | Logical address |
|---|---|
| Identifies a storage location | Identifies a record identity |
| Can change when a record moves | Can remain stable |
| Can directly contain page/slot details | Usually needs a mapping or indirection |
| Simpler to implement | Requires additional management |

### 5. Stale Record Locator Problem

MyRDB currently supports page and slot reuse. Consider this sequence:

```text
RID = (5, 2) → Student A
```

Student A is deleted. Later, the same slot is reused:

```text
RID = (5, 2) → Student B
```

An old reference to `(5, 2)` could now accidentally identify Student B. This is a **stale record locator** problem.

### 6. Possible Solutions

One approach is to assign a stable logical Record ID and maintain a mapping to the current physical location:

```text
Record ID: 1001
       |
       ↓
Location Mapping
       |
       ↓
Page 5, Slot 2
```

Another approach is to add a generation number to the locator:

```text
(page_id, slot_id, generation)
```

When a slot is reused, its generation changes. An old locator can then be recognized as stale.

### 7. MyRDB Connection

The current storage engine uses page and slot locations. Stable logical Record IDs or generation-based locators have **not yet been implemented**. We will inspect the actual storage code before choosing and implementing the final design.

**Key takeaway:** A physical locator tells the engine where a record is now; a logical identifier tells the engine which record it is, even if its location changes.

## 5.5 – SQL Parsing, Tokens, Syntax Trees & AST

### 1. SQL Parsing

SQL parsing analyses a SQL statement and determines its grammatical structure. The parser receives tokens from the lexer and checks how those tokens fit the SQL grammar.

Example:

```sql
SELECT name FROM students WHERE age > 18;
```

The parser identifies the SELECT operation, selected column, source table and filtering expression.

### 2. Tokens and Tokenization

A **token** is a meaningful unit recognized in an SQL statement. **Tokenization** is the process of splitting SQL text into tokens.

For the query:

```sql
SELECT age FROM students WHERE age > 18;
```

Typical tokens include:

| Text | Token category |
|---|---|
| `SELECT`, `FROM`, `WHERE` | Keyword |
| `age`, `students` | Identifier |
| `>` | Operator |
| `18` | Numeric literal |
| `;` | Statement terminator |

### 3. Lexer and Parser

The **lexer** (lexical analyser) converts raw SQL text into tokens. The **parser** consumes those tokens and checks their grammatical arrangement.

| Lexer | Parser |
|---|---|
| Reads characters from SQL text | Reads the token sequence |
| Produces tokens | Produces a structured query representation |
| Recognizes keywords, names, literals and operators | Checks grammar and clause structure |

### 4. Syntax Tree

A syntax tree represents the grammatical structure of a statement as a tree. Nodes represent constructs and their relationships.

### 5. Abstract Syntax Tree (AST)

An **Abstract Syntax Tree (AST)** is a structured representation of the meaningful operations and expressions in a query. It generally omits surface-level details that are not needed by later processing stages.

For example, a WHERE expression such as `age > 18` can be represented as a comparison node with `age` and `18` as its children.

### 6. Syntax Tree and AST

| Syntax Tree | AST |
|---|---|
| Represents grammatical structure | Represents essential logical structure |
| May preserve more grammar details | Omits unnecessary syntax details |
| Closely follows the grammar | Designed for later processing |

The exact distinction depends on the parser design; some systems use the terms loosely.


### 8. Example AST Shape

For:

```sql
SELECT name FROM students WHERE age > 18;
```

A simplified conceptual AST is:


### 9. MyRDB Connection

The intended SQL-processing pipeline is:


The project already has an `engine/parser.py` file, but its exact current responsibilities must be checked against the source code before deciding whether to extend it, split out a lexer, or introduce AST node classes. This overview does not claim that a complete lexer or AST implementation already exists.

**Expected outcome:** Understand how raw SQL becomes tokens, how tokens are parsed, and how an AST gives later SQL-engine stages a structured representation to process.

## 5.6 – Query Execution & Execution Plans (Overview)
### 1. Query Execution
- Meaning and purpose of query execution.
- How SQL queries are actually performed.
- Retrieving, inserting, updating and deleting records.
### 2. Execution Plans
- Meaning of an execution plan.
- How a database decides the steps required to execute a query.
- Role of execution plans in query processing.
### 3. Need for Execution Plans
- Why databases need execution plans.
- Difference between efficient and inefficient query execution.
- How execution plans help improve performance.
### 4. Query Execution Strategies
- Full Table Scan.
- Index Scan.
- Difference between scanning a table and using an index.
### 5. Query Executor
- Meaning and responsibilities.
- How it executes database operations.
- Interaction with the Storage Engine.
### 6. Logical Plan and Physical Plan
- Meaning of Logical Plan.
- Meaning of Physical Plan.
- Differences between logical and physical plans.
- Example of both plans for an SQL query.
### 7. Query Execution in MyRDB
- Planned Query Executor architecture.
- Interaction with Page Manager and Storage Engine.
- Execution of SELECT, INSERT, UPDATE and DELETE.
- Current implementation status and future development.
### 8. Important Terms
- Query Execution
- Execution Plan
- Query Executor
- Table Scan
- Index Scan
- Logical Plan
- Physical Plan
Main objective: Understand how MyRDB will convert a validated SQL query into actual database operations and retrieve or modify records efficiently.

## 5.7 – Query Evaluation, Filtering & WHERE Processing
### 1. Query Evaluation
- Meaning and purpose of query evaluation.
- How a database evaluates SQL queries.
- Identifying records that satisfy query conditions.
### 2. Filtering
- Meaning of filtering.
- How records are selected based on conditions.
- Difference between matching and non-matching records.
### 3. WHERE Clause
- Meaning and purpose of the WHERE clause.
- Use of WHERE in SELECT, UPDATE and DELETE.
- What happens when WHERE is omitted.
### 4. WHERE Operators
- Comparison operators (=, !=, >, <, >=, <=).
- Logical operators (AND, OR, NOT).
- Understanding conditions using examples.
### 5. Multiple Conditions
- Combining multiple conditions.
- AND and OR operations.
- Use of parentheses.
- Order of condition evaluation.
### 6. WHERE Processing
- Reading records.
- Accessing column values.
- Evaluating conditions.
- Including or skipping records based on results.
### 7. NULL Values
- Meaning of NULL.
- IS NULL and IS NOT NULL.
- SQL three-valued logic: TRUE, FALSE and UNKNOWN.
- How NULL affects WHERE conditions.
### 8. WHERE Processing in MyRDB
- Role of the Query Executor.
- Condition evaluation and record filtering.
- Interaction with the Storage Engine.
- Planned implementation in MyRDB.
### 9. Important Points
- WHERE clause and filtering.
- Comparison and logical operators.
- Multiple-condition evaluation.
- NULL handling.
- Index usage during filtering.
Main objective: Understand how MyRDB will evaluate WHERE conditions and select only the records that satisfy the requested criteria.

# ** 5.8 – Indexing Internals & B+ Tree  **

### **1. Indexing**

- Indexing is a technique used to improve data retrieval speed.
- It stores searchable key values with references to actual records.
- Reduces unnecessary full table scans.
- Requires additional storage and maintenance.

### **2. Database Index**

- An index contains indexed column values and record locations.
- Example: `ID → (page_id, slot_id)`.
- Helps locate records without scanning the entire table.

### **3. Types of Indexes**

- **Primary Index:** Based on a primary key.
- **Secondary Index:** Based on a non-primary-key column.
- **Clustered Index:** Associated with the physical organization of records.
- **Non-Clustered Index:** Stored separately with references to records.

### **4. B+ Tree**

- A balanced tree data structure used for database indexing.
- Stores keys in sorted order.
- Supports efficient searching, insertion, deletion and range queries.
- All leaf nodes remain at the same level.
- Leaf nodes are linked.

### **5. B+ Tree Structure**

- **Root Node:** Starting point of searching.
- **Internal Nodes:** Store keys and child pointers.
- **Leaf Nodes:** Store indexed keys and record references.

### **6. B+ Tree Operations**

- **Searching:** Traverses root to leaf node.
- **Insertion:** Adds keys in sorted order; splits overflowing nodes.
- **Deletion:** Removes keys; may require redistribution or merging.
- **Range Scanning:** Uses linked leaf nodes to retrieve sequential keys.

### **7. Alternative Indexing Structures**

- **Hash Index:** Efficient for equality searches, not range queries.
- **LSM Tree:** Suitable for write-heavy workloads.
- **AVL / Red-Black Tree:** Self-balancing binary search trees.
- **Trie / Radix Tree:** Useful for prefix-based searching.

### **8. Why B+ Tree in MyRDB?**

- Suitable for page-based disk storage.
- Reduces tree height and disk-page accesses.
- Supports equality and range searches.
- Maintains sorted keys.
- Widely used in real database systems.

### **9. Indexing in Real DBMSs**

| Database     | Indexing structure     |
| ------------ | ---------------------- |
| MySQL InnoDB | B+ Tree                |
| PostgreSQL   | B-Tree                 |
| SQLite       | B-Tree                 |
| SQL Server   | B+ Tree                |
| Cassandra    | LSM-based architecture |

### **10. B+ Tree in MyRDB**

- Planned implementation: `engine/btree.py`.
- Primary keys will act as indexed keys.
- Index entries map keys to `(page_id, slot_id)`.
- Page Manager will locate the actual records.
- Linked leaves will support range scans.
- Complete B+ Tree integration is still pending.

**Architecture to remember:**

`Primary Key → B+ Tree → (page_id, slot_id) → Page Manager → Record`

**Final takeaway:** B+ Tree is a general-purpose indexing structure that fits MyRDB's page-based storage architecture and supports efficient searching as well as range queries.


## 5.9 – UPDATE Internals, Record Relocation & Index Maintenance 
### 1. UPDATE Internals
Meaning and purpose of UPDATE.

Internal steps involved in modifying records.

How a database identifies and accesses an existing record.

### 2. Record Location
Physical record locator (page_id, slot_id).

How Page Manager locates records.

Difference between physical location and permanent record identity.

### 3. In-Place UPDATE
Meaning of In-Place UPDATE.

Modifying records at their existing storage location.

Conditions required for in-place modification.

### 4. Record Relocation
Meaning of Record Relocation.

Why updated records may need to move to another page.

Steps involved in relocating a record.

Insertion of the updated record and deletion of the old record.

### 5. Page Fragmentation
Meaning of page fragmentation.

Causes of fragmented free space.

Difference between total free space and contiguous free space.

### 6. Page Compaction
Meaning and purpose of page compaction.

Reorganizing active records.

Reclaiming contiguous free space.

Role of Page.compact() in MyRDB.

### 7. Index Maintenance During UPDATE
Meaning and importance of index maintenance.

Updating index references after record relocation.

Handling changes to indexed and non-indexed columns.

### 8. Primary Key UPDATE
Changing an existing primary key.

Removing the old index entry.

Inserting the new index entry.

Primary-key uniqueness and constraint checking.

### 9. UPDATE in Real DBMSs
UPDATE handling in MySQL InnoDB.

PostgreSQL row versions and MVCC.

SQLite B-Tree-based storage.

Differences in internal UPDATE mechanisms.

### 10. UPDATE in MyRDB
Existing multi-page UPDATE functionality.

Record relocation and free-space management.

Page compaction and empty-page reuse.

Planned B+ Tree index maintenance.

Current limitations and connection with Chapter 6.

### 11. Important Terms
     UPDATE

     In-Place UPDATE

     Record Relocation

     Page Fragmentation

     Page Compaction

     Index Maintenance

     Primary Key Update

     Record Locator

`Main objective: Understand how databases modify records, handle record growth, relocate records between pages and maintain index consistency during UPDATE operations.`

# 5.10 – JOIN Algorithms & Multi-table Query Processing

### **1. JOIN Fundamentals**

     - Meaning and purpose of JOIN.
     - Why databases use JOINs.
     - Combining related records from multiple tables.

### **2. Types of SQL JOINs**

     - INNER JOIN.
     - LEFT JOIN (LEFT OUTER JOIN).
     - RIGHT JOIN (RIGHT OUTER JOIN).
     - FULL OUTER JOIN.
     - CROSS JOIN.
     - Differences between JOIN types with examples.

### **3. JOIN Processing**

     - Meaning of JOIN processing.
     - How databases identify matching records.
     - Steps involved in combining records from multiple tables.

### **4. JOIN Algorithms**

     - Meaning and purpose of JOIN algorithms.
     - Why databases need different JOIN algorithms.
     - Factors affecting JOIN algorithm selection.

### **5. Nested Loop Join**

     - Meaning and internal working.
     - Outer and inner table concepts.
     - Record-by-record comparison.
     - Time complexity.
     - Advantages and limitations.

### **6. Hash Join**

     - Meaning and internal working.
     - Build phase and Probe phase.
     - Hash table usage.
     - Time complexity.
     - Advantages and limitations.

### **7. Sort-Merge Join**

     - Meaning and internal working.
     - Sorting both tables using JOIN columns.
     - Merging and comparing sorted records.
     - Time complexity.
     - Advantages and limitations.

### **8. Comparison of JOIN Algorithms**

     - Nested Loop Join vs Hash Join vs Sort-Merge Join.
     - Memory requirements.
     - Sorting requirements.
     - Suitable use cases.
     - Performance differences.

### **9. Multi-table Query Processing**

     - Meaning of multi-table JOIN.
     - Joining three or more tables.
     - Processing multiple JOIN conditions.
     - Handling intermediate results.

### **10. JOIN Order Optimization**

     - Meaning and importance of JOIN order.
     - Different possible JOIN sequences.
     - Table sizes and intermediate results.
     - Role of the Query Optimizer.
     - Estimating execution cost.

### **11. JOIN Processing in Real DBMSs**

     - JOIN algorithms used by MySQL.
     - JOIN algorithms used by PostgreSQL.
     - JOIN processing in SQL Server.
     - JOIN processing in SQLite.
     - Comparison of real-world approaches.

### **12. JOIN Processing in MyRDB**

     - Planned multi-table INNER JOIN support.
     - JOIN validation and execution.
     - Initial Nested Loop Join implementation.
     - Future Hash Join and Sort-Merge Join optimizations.
     - Interaction with the Query Executor and Storage Engine.

### **13. Important Terms**

     - JOIN
     - INNER JOIN
     - LEFT JOIN
     - RIGHT JOIN
     - FULL OUTER JOIN
     - CROSS JOIN
     - Nested Loop Join
     - Hash Join
     - Sort-Merge Join
     - JOIN Order
     - JOIN Optimization

** Main objective: ** `Understand how databases combine records from multiple tables, how different JOIN algorithms work, and how MyRDB can execute multi-table JOIN queries efficiently.`


# 5.11 – End-to-End Query Processing & Performance Analysis

## **1. End-to-End Query Processing**

It is the complete process of executing an SQL query, from receiving the query to returning the final result.

Example:

```
SELECT * FROM students WHERE id = 10;
```

## **2. Query Processing Stages**

A database performs these major steps:

1. Query Input
2. SQL Parsing
3. Semantic Validation
4. Query Optimization
5. Query Execution
6. Storage Access
7. Result Generation

## **3. Query Performance**

Query performance measures how efficiently a database executes queries.

Important metrics:

- Execution Time
- Latency
- Throughput
- Memory Usage
- Disk I/O

## **4. Query Optimization**

Query optimization selects an efficient way to execute a query.

Example:

- Full Table Scan
- Index Scan

The database chooses a suitable strategy based on estimated execution cost.

## **5. Performance Factors**

- Table size.
- Index availability.
- Query complexity.
- Memory availability.
- Disk I/O.
- Data distribution.

## **6. Benchmarking**

Benchmarking measures database performance through tests such as:

- INSERT testing.
- SELECT testing.
- UPDATE and DELETE testing.
- JOIN performance.
- Index performance.

## **7. EXPLAIN**

`EXPLAIN` displays the execution strategy selected for a query.

It helps identify:

- Index usage.
- Table scans.
- JOIN methods.
- Estimated rows.
- Execution cost.

## **8. MyRDB Connection**

Our planned architecture:

`SQL → Parser → Validator → Optimizer → Executor → Storage Engine → Result`

We will eventually benchmark MyRDB's query execution, storage operations and indexing performance.

**Implementation status:** Complete query optimization, EXPLAIN and performance analysis are planned; they are not yet confirmed as implemented.

## **9. Important Terms**

- End-to-End Query Processing
- Query Optimization
- Execution Time
- Throughput
- Latency
- Disk I/O
- Benchmarking
- EXPLAIN

** Key understanding: ** `Chapter 5 connects SQL processing with physical storage and explains how a database executes queries efficiently.`