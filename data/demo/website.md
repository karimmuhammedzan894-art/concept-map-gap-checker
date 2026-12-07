# How a Website Works
From an address in the browser to a page with data from a database.

## Client and server
The client (browser) sends requests, the server handles them and sends responses.
importance: 5
Q: What is the program that sends the user's requests called?
A: client
K: client, browser
Q(mc): Who answers the browser's request?
- *the server
- the router
- the monitor
Q(self): Why is the client and server split useful?
A: One server can serve many clients, and the logic and data are kept and protected in one place.

## HTTP
The protocol of requests and responses between client and server.
importance: 5
requires: Client and server
Q: Which HTTP status code means "not found"?
A: 404
K: 404
Q(mc): Which method is usually used to get a page?
- POST
- *GET
- DELETE
Q(self): What does an HTTP request consist of?
A: A method, an address, headers and sometimes a body.

## URL and DNS
The address of a resource, and the service that turns a domain name into an IP address.
importance: 3
requires: Client and server
Q: What does DNS do?
A: turns a domain into an ip address
K: domain, ip
Q(mc): Which part of https://example.com/page is the domain name?
- https
- *example.com
- page
Q(self): Why do we need domain names?
A: Names are easier to remember than numeric IP addresses.

## HTML
A markup language that describes the structure of a page.
importance: 4
requires: HTTP
Q: What is an HTML markup element such as p or div called?
A: tag
K: tag
Q(mc): What does HTML describe?
- *the structure and content of a page
- heavy calculations on the server
- data storage
Q(self): How is HTML different from CSS?
A: HTML gives structure and content, CSS gives the look.

## CSS
A style language: colours, sizes and layout of elements.
importance: 3
requires: HTML
Q: Which language controls how a page looks?
A: CSS
K: css
Q(mc): What does a CSS selector do?
- *picks the elements that get the styles
- sends a request to the server
- creates a database table
Q(self): What is the "cascade" in CSS?
A: The rules that decide which style wins when several apply, by specificity and order.

## JavaScript
A programming language that makes a page interactive in the browser.
importance: 4
requires: HTML
Q: Which programming language runs in the browser by default?
A: JavaScript
K: javascript
Q(mc): What can JavaScript do on a page?
- *change content and react to the user
- only set colours
- store passwords on the server
Q(self): What is the DOM?
A: The tree of objects the browser builds for a page, which JavaScript can change.

## API
An interface for programs to exchange data, usually over HTTP in JSON.
importance: 5
requires: HTTP, JavaScript
Q: In which format does an API most often return data?
A: JSON
K: json
Q(mc): What is a REST API?
- *a set of addresses and HTTP methods for working with resources
- a markup language
- a type of database
Q(self): Why does the front end need an API?
A: To get and send data to the server without reloading the page.

## Database
An organised store of data that the server works with.
importance: 4
requires: Client and server
Q: What is the query language of relational databases called?
A: SQL
K: sql
Q(mc): Why does a server need a database?
- *to keep data safe between requests
- to draw the page
- to speed up the internet
Q(self): How is a table in a relational database like a spreadsheet?
A: Rows are records, columns are fields of one type.

## Authentication
Proving who the user is: login with a password, sessions and cookies.
importance: 3
requires: API, Database
Q: What does the browser keep so the server recognises the user between requests?
A: cookie
K: cookie
Q(mc): How should passwords be stored in a database?
- as plain text
- *as salted hashes
- as an image
Q(self): How is authentication different from authorization?
A: Authentication is who you are, authorization is what you may do.

## HTTPS
HTTP with encryption (TLS): protection against eavesdropping and tampering.
importance: 3
requires: HTTP
Q: Which technology encrypts the traffic in HTTPS?
A: TLS
K: tls, ssl
Q(mc): What does HTTPS protect?
- *data in transit between client and server
- the server code from bugs
- the database from deletion
Q(self): Why is a certificate needed?
A: It proves the site belongs to who it claims to be.
