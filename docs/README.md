# Documentation

The database utilizes Neon with the following structure.

## Entity-Relationship Diagram

![An ER diagram for the dataset below](er.png)

## Database Markup Language Representation

``` DBML
Table members {
  bioguide_id varchar [primary key] // congressional id unique for all senators and representatives
  bioname varchar // congressperson's name LAST, First Middle
  party varchar // political party, one of {Republican, Democrat, Independent}
  state_abbrev varchar // two-letter state abbreviation ex. MA for the Commonwealth of Massachusetts
  district_code int // congressional district for representatives, 0 for senators
  born float // congressperson's year of birth
  nominate_dim1 float // the first dimension of the congressperson's DW-NOMINATE score (over entire career)
  nominate_dim2 float // the second dimension of the congressperson's DW-NOMINATE score (over entire career)
}

Table bios {
  bioguide_id varchar [primary key]  // congressional id unique for all senators and representatives
  bio text // bioguide.congress.gov biography (birth, education, congressional and professional achievements)
  embedding_1 float // Google Embedding-2 PCA first principal component
  embedding_2 float // Google Embeddign-2 PCA second principal component
}

Table bills {
  type varchar [primary key] // resolution type, one of HR and S (House and Senate bills), or _ Res (House and Senate resolutions)
  number int [primary key] // ordinal value corresponding to the chronological introduction of the type of bill or resolution
  sponsor varchar // bioguide id corresponding to the bill or resolution sponsor
  title text // name of the bill/resolution
  committee varchar // name of the committee to which the bill or resolution was referred
  introducedDate date // date that the bill or resolution was introduced in congress
  Indexes {
    (type, number) [pk] // composite key corresponding to the key and number of the bill/resolution (which uniquely identify it)
  }
}

Table cosponsors {
  type varchar [primary key] // resolution type, one of HR and S (House and Senate bills), or _ Res (House and Senate resolutions)
  number int [primary key] // ordinal value corresponding to the chronological introduction of the type of bill or resolution
  sponsor varchar // the bioguide id for the (unique) sponsor of the bill given
  cosponsor varchar [primary key] // the bioguide id for one of the cosponsors if there are any, technically part of the composite primary key for the table, since the tuple of type, number, cosponsor uniquely identifies a bill
}
```
