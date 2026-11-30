<div align="center">

<a href="https://payam-resan.com">
  <img src=".github/assets/logo.svg" width="64" height="64" alt="Payam Resan">
</a>

<h1>Payam Resan SMS web service reference</h1>

The machine readable description of the <a href="https://payam-resan.com"><b>Payam Resan SMS panel</b></a> API<br>
the single source that the documentation, the language examples and the MCP server derive from

[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.1-0a7cbd)](specs/v3/openapi.yaml)
[![API](https://img.shields.io/badge/API-URL%20V1%20%2B%20SOAP%20V1%20%2B%20SOAP%20V2%20%2B%20V3%20%2B%20V4-777bb4)](https://payam-resan.com)
[![Lint](https://img.shields.io/badge/redocly-clean-2ea44f)](redocly.yaml)
[![License](https://img.shields.io/badge/license-MIT-6e7781)](LICENSE)

<a href="README.md">فارسی</a> · <b>English</b>

</div>

---

We own and develop the Payam Resan SMS web service. This repository is our
authoritative machine-readable API reference. Our documentation site, language
examples, client generators and MCP server consume these contracts. Our product
and engineering teams are responsible for keeping them consistent with the service.

## Contents

- [Layout](#layout)
- [Contract evidence](#contract-evidence)
- [URL V1 contract](#url-v1)
- [SOAP V1 contract](#soap-v1)
- [SOAP V2 contract](#soap-v2)
- [V3 contract](#v3)
  - [What you need to know about V3 responses](#v3-responses)
  - [Why the V3 code tables live outside the spec](#v3-code-tables)
  - [V3 code-table coverage](#v3-code-coverage)
  - [V3 integration details](#v3-integration)
  - [V3 request and schema details](#v3-requests)
- [V4 contract](#v4)
  - [V4 code-table coverage](#v4-code-coverage)
- [Validation](#validation)
- [Consumers](#consumers)
- [Maintenance](#maintenance)
- [License](#license)

<a id="layout"></a>

## Layout

```text
specs/
├── url-v1/
│   ├── openapi.yaml
│   └── codes/
├── soap-v1/
│   ├── service.wsdl
│   ├── openapi.yaml
│   └── codes/
├── soap-v2/
│   ├── service.wsdl
│   ├── openapi.yaml
│   └── codes/
├── v3/
│   ├── openapi.yaml
│   └── codes/
└── v4/
    ├── openapi.yaml
    └── codes/
scripts/
└── validate.py
```

[URL V1](specs/url-v1/openapi.yaml) contains one sending operation;
[SOAP V1](specs/soap-v1/openapi.yaml) contains five SOAP operations at one HTTP endpoint;
its native XML contract is maintained in [the version's WSDL](specs/soap-v1/service.wsdl).
[SOAP V2](specs/soap-v2/openapi.yaml) contains seven SOAP operations at one HTTP endpoint;
its native XML contract is maintained in [the version's WSDL](specs/soap-v2/service.wsdl).
[V3](specs/v3/openapi.yaml) contains 13 operations across 11 paths;
[V4](specs/v4/openapi.yaml) contains 26 operations across 24 paths.
For new implementations, use V4.
Each version has its own folder. Adding a version does not move or rename
existing version files.

OpenAPI definitions and code tables are maintained directly under `specs/`.
Changes must preserve each version's verified technical information.

<a id="contract-evidence"></a>

## Contract evidence

Our development team maintains the URL V1 reference. Implementation review
and runtime confirmation are recorded separately.

SOAP V1 and SOAP V2 combine their published WSDLs with our development team's manual,
revision 2.08. Names, element order, optional fields and nil handling follow
the WSDL. Manual code descriptions and runtime observations retain separate
sources and verification scopes.

V3 combines the development team's approved reference with additive Swagger
information. Descriptions, errors, retry and polling policies are preserved
in [the V3 reference](specs/v3/openapi.yaml).
An omission in Swagger is not a reason to remove approved information.
V4 uses its own Swagger and confirmed team details. V3 behavior is not copied
into V4 without confirmation.

Our published sources are [V3 Swagger](https://www.payam-resan.com/api/V3/swagger.json)
and [V4 Swagger](https://www.payam-resan.com/uapi/v4/swagger.json).
Source verification and runtime confirmation are recorded separately.
In code tables, `confirmed: false` means there is no independent runtime
confirmation; code values and labels still follow the recorded source.

Our sandbox bases are:

- V3: `https://www.payam-resan.com/api/V3SandBox`
- V4: `https://www.payam-resan.com/uapi/v4/sandbox`

The V3 address is team-confirmed; the V4 address is published in V4 Swagger.

Our published contract excludes V4 `SendMultiple` from sandbox.

<a id="url-v1"></a>

## URL V1 contract

Our [URL V1 reference](specs/url-v1/openapi.yaml) documents
`GET https://www.payam-resan.com/APISend.aspx` with five required query
parameters: `Username`, `Password`, `From`, `To` and `Text`. Their values are
strings and must be URL-encoded. Credentials and message text travel in the URL;
keep complete request URLs out of logs.

After a successful HTTP response, trim the response body and compare it as text:
`1` means the request reached the panel; `0` means it did not. Neither value is
a delivery status or message ID. The [panel-result table](specs/url-v1/codes/result-codes.yaml)
and [HTTP inventory](specs/url-v1/codes/http-status.yaml) describe these separately.

The operation includes cURL and PHP samples under `x-codeSamples`. Both use
environment settings for credentials, sender, recipient and message. Running
either sample sends a real SMS. Result rows retain `confirmed: false` because
their source is the implementation review, without independent live confirmation.

<a id="soap-v1"></a>

## SOAP V1 contract

The service endpoint is `https://www.payam-resan.com/ws/v1/ws.asmx`.
The [published WSDL](https://www.payam-resan.com/ws/v1/ws.asmx?WSDL)
defines both SOAP 1.1 and SOAP 1.2. Five methods share one POST endpoint;
the action and element inside `Body` identify the operation. Credentials
are XML body elements named `Username` and `PassWord`. Preserve the exact
spellings `MessageBodie` and `messagesId`.

| Operation | Input and result |
| --- | --- |
| `SendMessage` | One text for up to 99 recipients; positive results are message IDs and negative results are error codes |
| `GetMessagesStatus` | A `long` ID array with corresponding results; zero is also a delivery status |
| `GetCredit` | A separate `double` result named `GetCreditResult` |
| `GeCredit` | A separate `double` result named `GeCreditResult` |
| `GetAllMessages` | Rows plus the separate input/output `int32` parameter `ErrNum` |

Our manual specifies at most 99 IDs and two calls per second for status queries.
Inbox retrieval marks messages as retrieved, requires at least five seconds
between calls, and accepts a requested count of 1–99. An empty `destNumber`
selects all lines. Preserve `ErrNum` separately from a possible error in result
cell `[0][0]`. Each row contains the ID, recipient, sender, text and reception date,
in that order.

HTTP success, API success and message delivery are separate. With invalid
credentials, both credit operations returned `-1` with HTTP 200; this verifies
that case rather than establishing identical behavior in every case.

The [errors](specs/soap-v1/codes/error-codes.yaml),
[delivery states](specs/soap-v1/codes/status-codes.yaml),
[message types](specs/soap-v1/codes/message-types.yaml) and
[HTTP inventory](specs/soap-v1/codes/http-status.yaml) remain separate.
The OpenAPI reference includes PHP samples for all five methods, XML for both
protocols, and a cURL credit query. PHP samples use `SOAP_SINGLE_ELEMENT_ARRAYS`
to preserve a single inbox row. Executing the sending sample sends SMS;
executing the inbox sample changes message retrieval state.

<a id="soap-v2"></a>

## SOAP V2 contract

The [SOAP V2 reference](specs/soap-v2/openapi.yaml) describes seven operations
at `https://www.payam-resan.com/ws/v2/ws.asmx`. Its
[native WSDL](specs/soap-v2/service.wsdl), also
[published by the service](https://www.payam-resan.com/ws/v2/ws.asmx?WSDL),
defines SOAP 1.1 and SOAP 1.2. The shared methods have the same XML declarations
as SOAP V1; each version retains its own contract and verification metadata.
SOAP V2 adds `SendMessageMultiple` and `Throw_error` at the same POST endpoint.
The service version is V2; the protocol versions remain SOAP 1.1 and SOAP 1.2.

| Operation | Input and result |
| --- | --- |
| `SendMessage` | One text for up to 99 recipients; `Type` and `AllowedDelay` are scalar integers |
| `SendMessageMultiple` | Recipient, text, sender and delay arrays; no `Type` parameter; positive results are message IDs and negative results are error codes |
| `GetMessagesStatus` | A `long` ID array with corresponding results; zero is also a delivery status |
| `GetCredit` | A separate `double` result named `GetCreditResult` |
| `GeCredit` | A separate `double` result named `GeCreditResult` |
| `GetAllMessages` | Rows plus the separate input/output `int32` parameter `ErrNum` |
| `Throw_error` | An empty request element and a required boolean `Throw_errorResult`, as declared in WSDL |

The confirmed sending limit is 99 recipients for both sending methods.
Our manual allows each `MessageBodie`, `SenderNumber` and `AllowedDelay` array
in `SendMessageMultiple` to contain one shared value or one value per recipient.
Text, recipient and sender items use `string` elements; delay items use `int`.
Allowed delay is 0–24 hours, with zero meaning unlimited before a message leaves
the service. Preserve the exact field names, namespaces and XML element order.

Our manual specifies at most 99 IDs and two calls per second for status queries.
Inbox retrieval covers the last week, marks messages as retrieved and requires
at least five seconds between calls. The requested count is 1–99; an empty
`destNumber` selects all lines. Each row contains ID, recipient, sender, text and
reception date, in that order. Keep `ErrNum` separate from an error in cell `[0][0]`.

With invalid credentials, both credit methods returned `-1` with HTTP 200.
Status-query observations retain their own triggers and dates, separately from
the manual's code descriptions. These observations do not establish that every
shared method behaves identically across SOAP V1 and SOAP V2.

The [errors](specs/soap-v2/codes/error-codes.yaml),
[delivery states](specs/soap-v2/codes/status-codes.yaml),
[message types](specs/soap-v2/codes/message-types.yaml) and
[HTTP inventory](specs/soap-v2/codes/http-status.yaml) are maintained for SOAP V2.
Internal errors from `-40` through `-30` share one range entry.
The OpenAPI reference includes PHP samples for all seven methods, XML for both
protocols and a cURL credit query. PHP samples target 64-bit PHP 8.1 or later,
with the SOAP extension; the multiple-send sample reads its arrays from JSON
environment settings. Sending samples send real SMS, and inbox retrieval
changes message retrieval state. `Throw_error` is documented by its WSDL shape;
its boolean declaration does not establish runtime behavior.

<a id="v3"></a>

## V3 contract

<a id="v3-responses"></a>

### What you need to know about V3 responses

Three V3 behaviours of the service that shape every integration:

| Behaviour                                                          | What it means for you                                                                              |
| ------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| All 13 V3 operations document `200`, `429` and `default` responses | inspect `Success` when the normal envelope is present; HTTP errors may use another response format |
| `ErrorCode` means something only on failure                        | until `Success` is `false`, reading it is meaningless                                              |
| The key travels inside the request                                 | a query parameter on `GET`, a body field on `POST`, never a header                                 |

All three V3 behaviours are described in full in the `info` section of
[`openapi.yaml`](specs/v3/openapi.yaml).

<a id="v3-code-tables"></a>

### Why the V3 code tables live outside the spec

The V3 `ErrorCode` and `StatusCode` values are needed in two places: as an
`enum` in the response schema, and as a "what does this number mean" table that the
documentation, the examples and the MCP server render. Neither is enough on its
own, and keeping the Persian text inside the `description` of an enum makes it
practically unusable.

So the V3 numbers stay in the spec, the text lives in `specs/v3/codes/`, and
[`scripts/validate.py`](scripts/validate.py) fails if the two drift apart.

<a id="v3-code-coverage"></a>

### V3 code-table coverage

| Table                                                         | What it holds                                                                                      |
| ------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| [HTTP responses](specs/v3/codes/http-status.yaml)             | responses, schemas and examples for all 13 operations                                              |
| [`error-codes.yaml`](specs/v3/codes/error-codes.yaml)         | 20 current error codes and one retained non-current row, with causes, remedies and `retry` classes |
| [`status-codes.yaml`](specs/v3/codes/status-codes.yaml)       | 22 message states, `0` to `21`, each with a `disposition`                                          |
| [`template-status.yaml`](specs/v3/codes/template-status.yaml) | 3 template approval states                                                                         |

The `retry` class says whether repeating a request can help, and `disposition`
says when a status polling loop should stop. Both exist so that a program can
decide without guessing.

Rows marked `exists: false` preserve the approved team reference and are
excluded from the current V3 error enum.

<a id="v3-integration"></a>

### V3 integration details

| Detail                            | What to do                                                                                                                             |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| V3 `GetInbox` retrieval           | returned messages are permanently removed from the inbox; store them immediately because they can only be retrieved once               |
| The sender field in V3 `GetInbox` | it is named `Form`, not `From`. It is documented exactly that way so your code matches the real response                               |
| V3 template status                | the API publishes states `1`–`3`, and only `2` is sendable; the panel separates two rejection states, but the API returns `3` for both |

<a id="v3-requests"></a>

### V3 request and schema details

V3 requires `ApiKey` in GET query parameters or POST JSON. The `SendTokenSingle`
parameters are `p1` through `p10` in both variants.

`SendTokenSingleConcatParam` has GET and POST operations.
Template values travel in one `p` string, separated by `;`.
POST takes the key and values in the JSON body. `TemplateKey` is required in
both variants; POST defines it as a non-null string, while GET declares it
nullable. These declarations come from V3 Swagger.

All 13 operations document the optional `source-app` header (at most 100
characters), HTTP 429 and a default response. The header identifies the calling
application and does not replace `ApiKey`. Clients must not assume every
failure has the normal JSON envelope. The recipient arrays in `SendBulk`,
`SendMultiple` and `SendTokenMulti` require 1–99 items. Response schemas represent nullable
fields explicitly; inbox message IDs use `int64` and account credit uses the
`decimal` format.

<a id="v4"></a>

## V4 contract

V4 covers single and bulk SMS, template sending, SMS and voice OTP, delivery
and account queries, inbox, phonebook management and campaigns. Most operations
use POST; two template-send operations also offer GET. The required key is
`apiKey` in POST JSON and `ApiKey` in GET query parameters. The optional
`source-app` header identifies the calling application and does not replace the key.

All 26 operations document HTTP `200`, `429` and `default` responses.
Check `success` in the V4 envelope; HTTP errors may use another response format.

`POST /uapi/v4/GetToken` accepts `{"apiKey":"YOUR_API_KEY"}` and lists
templates and their approval states. It does not issue login tokens.
The key must be a non-null string. Its response fields are `success`,
`errorCode`, `error`, `moreInfo` and `result`. Template items contain `key`,
`textTemplate` and `status`, with no voice-template property. There are four
template states, including `RejectedPermanently` (4).

Single-template GET parameters use `P1` through `P10`, or `P` for the
semicolon-separated variant. POST JSON uses `p1` through `p10`, or `p`.
Message IDs and trace IDs declared as strings remain strings. V4 amounts are in rials.

V4 timestamps are timezone-free Tehran local time, based on `UTC+03:30`.
Fields with `format: date-time-local` use `YYYY-MM-DDTHH:mm:ss` with an
optional fractional second and no timezone suffix. Campaign examples retain
this wire format. Inbox `time` uses `yyyy-MM-dd HH:mm:ss`.

V4 independently publishes 24 API errors, 22 delivery states and four
template states, including permanent rejection as state `4`. API error `20`
means an OTP quota limit; HTTP rate limiting uses `429`. Each V4 code table
records its own Swagger source, capture date and hash.

The template-send operations require `TemplateKey` in GET and `templateKey`
in JSON. The `recipients` arrays in `Send`, `SendBulk`, `SendMultiple` and
`SendTokenMulti` require at least one item. Phonebook creation requires
`name`; creation with contacts also requires a nonempty `contacts` array,
and every contact requires `mobile`.

<a id="v4-code-coverage"></a>

### V4 code-table coverage

| Table                                                                | Contents      |
| -------------------------------------------------------------------- | ------------- |
| [V4 HTTP responses](specs/v4/codes/http-status.yaml)                 | 26 operations |
| [V4 errors](specs/v4/codes/error-codes.yaml)                         | 24 codes      |
| [V4 delivery](specs/v4/codes/status-codes.yaml)                      | 22 states     |
| [V4 templates](specs/v4/codes/template-status.yaml)                  | 4 states      |
| [Campaign progress](specs/v4/codes/campaign-status.yaml)             | 6 states      |
| [Campaign filters](specs/v4/codes/campaign-filter-status.yaml)       | 3 values      |
| [Campaign recipients](specs/v4/codes/campaign-recipient-status.yaml) | 32 states     |

The V4 `retry`, `disposition` and `sendable` fields are `null` where no
V4-specific policy is confirmed. These values do not inherit V3 policies.
The HTTP inventory preserves each operation's response schemas and examples.

<a id="validation"></a>

## Validation

Structural, code-table and README formatting checks require PyYAML.

```bash
python3 scripts/validate.py
```

Run the independent OpenAPI check with Redocly:

```bash
docker run --rm -v "$PWD":/spec -w /spec redocly/cli lint specs/url-v1/openapi.yaml specs/soap-v1/openapi.yaml specs/soap-v2/openapi.yaml specs/v3/openapi.yaml specs/v4/openapi.yaml
```

Podman can replace Docker. With the image already downloaded,
`--pull=never --network=none` permits an offline run.
[Our Redocly configuration](redocly.yaml) records validation rules and exceptions.

SOAP V1 and SOAP V2 checks also reconcile code tables, operations, actions, element order,
required fields, nil handling and the native WSDL hash.

The validator reports verification warnings separately from errors.
Its `--strict` option also fails on warnings; `--gaps` lists the code rows
without independent confirmation.

<a id="consumers"></a>

## Consumers

| Consumer                                                          | Input                           |
| ----------------------------------------------------------------- | ------------------------------- |
| [Our documentation site](https://docs.payam-resan.com)            | Reference pages and code tables |
| [Our language example repositories](https://github.com/Mojeshahr) | Method and field contracts      |
| MCP server and client generators                                  | Operations, schemas and codes   |

<a id="maintenance"></a>

## Maintenance

We track contract defects, implementation discrepancies and technical questions
in [Issues](https://github.com/Mojeshahr/sms-webservice-spec/issues).

<a id="license"></a>

## License

Released under the MIT license. Full text in [`LICENSE`](LICENSE).

<br>
<div align="center">
  <sub>
    <img src=".github/assets/logo.svg" width="16" height="16" alt="" align="top">
    &nbsp;<b>Payam Resan SMS panel - Moje Shahr</b>&nbsp;
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset=".github/assets/mojeshahr-dark.svg">
      <img src=".github/assets/mojeshahr-light.svg" width="16" height="16" alt="" align="top">
    </picture>
  </sub>
  <br>
  <sub>
    <a href="https://payam-resan.com">payam-resan.com</a>
    &nbsp;·&nbsp;
    <a href="https://mojeshahr.ir">mojeshahr.ir</a>
  </sub>
</div>
