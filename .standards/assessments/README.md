# Assessments (normal campaigns only)

One file per campaign topic, `<topic>.yaml`. Sensitive campaigns (security posture) never write here; their records live in the private `suna-bboard` repo.

```yaml
topic: example-topic
applies: true            # or false, with why
why: ...
status: not-started      # not-started | in-progress | done | waived
plan: ...
next_review: 2027-03-01  # YYYY-MM-DD; the check warns once it has passed
```
