## Measurements

Tables with more than two rounds show medians. Short checks show each trial.
Lower is better for all metrics except presented frames per second.

| Installed base APK | Size (MiB) |
|---|---:|
| Previous threaded GL | 32.86 |
| New GL | 25.84 |

### Repeated memory visits in both orders

Each row shows PSS in MiB in a fresh process. Rest adds 10 idle seconds.

| Visit | Before | 2 drags | 12 drags | 24 drags | After rest |
|---|---:|---:|---:|---:|---:|
| 1. Previous threaded GL | 155.2 | 197.3 | 197.2 | 201.8 | 197.2 |
| 2. New GL | 155.3 | 176.8 | 196.7 | 197.6 | 192.9 |
| 3. New GL | 154.8 | 187.5 | 196.6 | 192.9 | 192.8 |
| 4. Previous threaded GL | 155.5 | 191.9 | 192.8 | 202.4 | 197.7 |
