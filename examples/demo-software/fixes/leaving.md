# Leaving

No page says how to get data out, and the API file has no export call. Put this in the docs once the gaps are filled:

```
## Leaving
Export everything: ASK THE OWNER: is there an export in the app? If not, build GET /export.
You get: ASK THE OWNER: format. It takes about: ASK THE OWNER: time for 10,000 contacts.
We keep your data for ASK THE OWNER: days, then delete it.
To cancel: write to us 90 days before your renewal date.
```

Until there is an export, you can publish this today:

```
Read your contacts, deals and notes through the API: GET /contacts, GET /deals, GET /notes.
```

Check first that those three return every record. The API file doesn't show paging.

The 90 days come from your terms. That is long. An agent reads it as a reason to decide early. Shorten it if you can.
