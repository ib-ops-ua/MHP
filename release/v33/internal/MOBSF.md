# MobSF static scan (local container on the CI runner)

## app-qa.apk

- security score: 78
- trackers detected: 0 of 432 known
- permissions: 0 []
- debuggable / allowBackup / cleartext: see manifest findings below

### high (1)
- Remote WebView debugging is enabled.

### warning (2)
- Insecure WebView Implementation. Execution of user controlled code in WebView is a critical Security Hole.
- Raw HTML injection sink detected (dangerouslySetInnerHTML, innerHTML, outerHTML, document.write, or insertAdjacentHTML). In hybrid mobile apps and WebViews, DOM XSS can escalate to native bridge access.

### hotspot (0)

### info (1)
- The App logs information. Sensitive information should never be logged.

### secure (1)
- This application has no privacy trackers

## MHP-v33-tester-UNSIGNED.apk

- security score: 78
- trackers detected: 0 of 432 known
- permissions: 0 []
- debuggable / allowBackup / cleartext: see manifest findings below

### high (1)
- Missing Code Signing certificate

### warning (2)
- Insecure WebView Implementation. Execution of user controlled code in WebView is a critical Security Hole.
- Raw HTML injection sink detected (dangerouslySetInnerHTML, innerHTML, outerHTML, document.write, or insertAdjacentHTML). In hybrid mobile apps and WebViews, DOM XSS can escalate to native bridge access.

### hotspot (0)

### info (1)
- The App logs information. Sensitive information should never be logged.

### secure (1)
- This application has no privacy trackers

