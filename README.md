# Windows checks

This branch starts the tests of the Wingsmith app on GitHub's Windows machines. The source of the app is not here: each run fetches it from a private
repository with a read-only key (secret `WINGSMITH_READ_TOKEN`) and removes it with the machine.

- `source.txt`: the commit to test. `rows.json`: which tests run on which machine (`"on": false` leaves one out; the verdicts of Task 13 also read the rows tests and e2e). A change to one of them starts a run.
- The logs show names of tests and PASS or FAIL. Everything else (the built app, output of the tools, pictures) goes from machine to machine encrypted
  (`pack.sh`), and the records of a run come back encrypted for `records.crt` as a draft release.
- There is no trigger for pull requests, so nobody else's code runs with the key.
