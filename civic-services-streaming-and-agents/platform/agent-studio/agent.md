# Agent Studio setup

The local `agent` command is deterministic and is not an Agent Studio project export.
A real hosted agent can use the same synthetic catalog contract and scenario.

1. Deploy the mock lookup service where the tool runtime can reach it, or build the
   equivalent read-only HTTP process group in [NiFi](../nifi/setup.md). The local
   server binds to loopback only; a hosted agent cannot reach that loopback.
   Have your platform administrator supply an approved private route and TLS.
2. Register one read-only HTTP tool called **Demo Service Lookup** using your
   release's supported HTTP tool mechanism. If only custom Python tools are
   available, implement the same constrained GET contract there. Avoid collecting
   arbitrary URLs or exposing a general HTTP client.
3. The tool accepts a single enum argument, `service`, with allowed values
   `directory`, `business_licensing`, and `zoning`. It should issue a
   `GET /services?service=<allowed-value>` on the fixed base URL. A successful
   response is a JSON object with `id`, `title`, `summary`, and
   `required_fields`. Use a bounded timeout, and report non-2xx responses as
   lookup failures rather than translating them into guidance.
4. Use the instruction below and test with both service records available, a
   known lookup failure, and the fixture with missing fields. Check the tool
   trace, not only the generated answer.

## Agent instruction

> You are a fictional civic-services guide, not a government representative.
> When asked about a fictional home bookkeeping business, call Demo Service
> Lookup for business_licensing and zoning before answering. Use only the
> returned summaries and required fields for agency guidance. Cite the returned
> record ID for each service. Clearly say this is a synthetic demonstration.
> Organize the answer under Relevant Services, Next Action, and Missing
> Information. Preserve supplied facts. A false value is an answer, not a
> missing fact. Do not say a permit is required, approved, or unnecessary. If
> a lookup fails, name the unavailable service and do not invent an answer.

### Demo input

> I want to start a fictional home bookkeeping business. No customers will visit,
> I won't handle food, and I won't remodel. What services should I check, and
> what information do you still need?

Grounding smoke test: expect both `demo:business-licensing` and `demo:zoning`.
A correct answer requests four missing fields and does not decide eligibility.
