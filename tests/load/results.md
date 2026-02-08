# Results 2026-02-08

A simple run with 1000 users ramping with 5 new per second.

Errors happened between 560-840 users.

❯ locust -f locustfile.py --host https://api.dev.celestscope.com
[2026-02-08 21:47:46,057] manwe/INFO/locust.main: Starting Locust 2.43.2
[2026-02-08 21:47:46,057] manwe/INFO/locust.main: Starting web interface at http://0.0.0.0:8089, press enter to open your default browser.
[2026-02-08 21:47:53,252] manwe/INFO/locust.runners: Ramping to 1000 users at a rate of 5.00 per second
[2026-02-08 21:51:12,424] manwe/INFO/locust.runners: All users spawned: {"HealthCheckUser": 77, "MixedWorkloadUser": 384, "MonitoringUser": 154, "NotificationUser": 154, "SceneViewerUser": 231} (1000 total users)
KeyboardInterrupt
2026-02-08T19:57:54Z
[2026-02-08 21:57:54,926] manwe/INFO/locust.main: Shutting down (exit code 1)
| Type     Name                                                                          # reqs      # fails | Avg     Min     Max    Med                                                   | req/s  failures/s  |
| ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- | ------------------ | ------------- | ------- | ------- | ------- | ------- | -------- | ----------- |
| POST     /login/access-token                                                                1     0(0.00%) | 268     268     268    268                                                   | 0.00        0.00   |
| GET      /monitorings/ [BROWSE]                                                         15497   257(1.66%) | 1264      12  346735     49                                                  | 26.09        0.43  |
| GET      /monitorings/ [INIT]                                                             614    27(4.40%) | 2257      33  286973    120                                                  | 1.03        0.05   |
| GET      /monitorings/ [LIST+AOIs]                                                       2953    56(1.90%) | 1565      12  330456     53                                                  | 4.97        0.09   |
| GET      /monitorings/ [LIST]                                                            9093   160(1.76%) | 1155      11  346277     51                                                  | 15.31        0.27  |
| GET      /monitorings/{id} [DETAIL]                                                      3024    38(1.26%) | 955      10  342426     42                                                   | 5.09        0.06   |
| GET      /monitorings/{id} [GET]                                                         5922   112(1.89%) | 1206      11  329956     44                                                  | 9.97        0.19   |
| GET      /monitorings/{id}/scenes [LIST]                                                13537   221(1.63%) | 1186      12  347393     54                                                  | 22.79        0.37  |
| GET      /monitorings/{id}/scenes [VIEW]                                                12090   225(1.86%) | 1249      13  347027     53                                                  | 20.36        0.38  |
| GET      /notifications [LIST]                                                           8881   164(1.85%) | 1081      12  342863     48                                                  | 14.95        0.28  |
| GET      /notifications [UNREAD COUNT]                                                  16224   311(1.92%) | 1253      11  343372     45                                                  | 27.32        0.52  |
| PATCH    /notifications/{id}/read [MARK READ]                                            2280    43(1.89%) | 1005       9  342440     53                                                  | 3.84        0.07   |
| GET      /scenes [LIST ALL]                                                              5016    97(1.93%) | 1281      13  330557     49                                                  | 8.45        0.16   |
| GET      /scenes/{id} [DETAIL]                                                           4798    84(1.75%) | 1057      14  329940     74                                                  | 8.08        0.14   |
| GET      /scenes/{id} [GET+URL]                                                          7376   145(1.97%) | 1082      11  336104     65                                                  | 12.42        0.24  |
| GET      /utils/health-check/                                                           10854     0(0.00%) | 29       5    1158     13                                                    | 18.28        0.00  |
| --------                                                                                                   | ---------------------------------------------------------------------------- | -------            | ------------- | ------- | ------- | ------- | ------- | -------- | ----------- |
| Aggregated                                                                    118160  1940(1.64%)          | 1094       5  347393     47                                                  | 198.95        3.27 |

Response time percentiles (approximated)
Type     Name                                                                                  50%    66%    75%    80%    90%    95%    98%    99%  99.9% 99.99%   100% # reqs
--------|--------------------------------------------------------------------------------|--------|------|------|------|------|------|------|------|------|------|------|------
POST     /login/access-token                                                                   270    270    270    270    270    270    270    270    270    270    270      1
GET      /monitorings/ [BROWSE]                                                                 49     72     94    120    260    520    820   1100 313000 346000 347000  15497
GET      /monitorings/ [INIT]                                                                  120    170    230    350    650    830   1300  61000 287000 287000 287000    614
GET      /monitorings/ [LIST+AOIs]                                                              53     77    100    120    280    570    870   1200 325000 330000 330000   2953
GET      /monitorings/ [LIST]                                                                   51     75    100    120    260    520    850   1100 292000 346000 346000   9093
GET      /monitorings/{id} [DETAIL]                                                             42     62     85    100    220    450    830   1000 313000 342000 342000   3024
GET      /monitorings/{id} [GET]                                                                44     65     87    110    240    510    820   1100 318000 330000 330000   5922
GET      /monitorings/{id}/scenes [LIST]                                                        54     78    100    130    260    520    830   1100 316000 347000 347000  13537
GET      /monitorings/{id}/scenes [VIEW]                                                        53     77    100    130    270    550    860   1100 315000 347000 347000  12090
GET      /notifications [LIST]                                                                  48     71     92    110    250    490    830   1100 262000 343000 343000   8881
GET      /notifications [UNREAD COUNT]                                                          45     66     87    110    240    510    810   1000 316000 343000 343000  16224
PATCH    /notifications/{id}/read [MARK READ]                                                   53     77    100    120    240    480    830   1100 324000 342000 342000   2280
GET      /scenes [LIST ALL]                                                                     49     70     92    110    260    530    840   1100 316000 331000 331000   5016
GET      /scenes/{id} [DETAIL]                                                                  74    100    130    160    310    580    890   1200 289000 330000 330000   4798
GET      /scenes/{id} [GET+URL]                                                                 65     90    120    140    280    530    850   1100 316000 336000 336000   7376
GET      /utils/health-check/                                                                   13     17     21     25     48    110    250    340    730   1100   1200  10854
--------|--------------------------------------------------------------------------------|--------|------|------|------|------|------|------|------|------|------|------|------
         Aggregated                                                                             47     71     93    110    240    490    810   1100 313000 343000 347000 118160

Error report
# occurrences      Error
------------------|---------------------------------------------------------------------------------------------------------------------------------------------
225                GET /monitorings/{id}/scenes [VIEW]: HTTPError('500 Server Error: Internal Server Error for url: /monitorings/{id}/scenes [VIEW]')
84                 GET /scenes/{id} [DETAIL]: HTTPError('500 Server Error: Internal Server Error for url: /scenes/{id} [DETAIL]')
164                GET /notifications [LIST]: HTTPError('500 Server Error: Internal Server Error for url: /notifications [LIST]')
311                GET /notifications [UNREAD COUNT]: HTTPError('500 Server Error: Internal Server Error for url: /notifications [UNREAD COUNT]')
145                GET /scenes/{id} [GET+URL]: HTTPError('500 Server Error: Internal Server Error for url: /scenes/{id} [GET+URL]')
38                 GET /monitorings/{id} [DETAIL]: HTTPError('500 Server Error: Internal Server Error for url: /monitorings/{id} [DETAIL]')
160                GET /monitorings/ [LIST]: HTTPError('500 Server Error: Internal Server Error for url: /monitorings/ [LIST]')
11                 PATCH /notifications/{id}/read [MARK READ]: HTTPError('502 Server Error: Bad Gateway for url: /notifications/{id}/read [MARK READ]')
257                GET /monitorings/ [BROWSE]: HTTPError('500 Server Error: Internal Server Error for url: /monitorings/ [BROWSE]')
221                GET /monitorings/{id}/scenes [LIST]: HTTPError('500 Server Error: Internal Server Error for url: /monitorings/{id}/scenes [LIST]')
97                 GET /scenes [LIST ALL]: HTTPError('500 Server Error: Internal Server Error for url: /scenes [LIST ALL]')
112                GET /monitorings/{id} [GET]: HTTPError('500 Server Error: Internal Server Error for url: /monitorings/{id} [GET]')
27                 GET /monitorings/ [INIT]: HTTPError('500 Server Error: Internal Server Error for url: /monitorings/ [INIT]')
32                 PATCH /notifications/{id}/read [MARK READ]: HTTPError('500 Server Error: Internal Server Error for url: /notifications/{id}/read [MARK READ]')
56                 GET /monitorings/ [LIST+AOIs]: HTTPError('500 Server Error: Internal Server Error for url: /monitorings/ [LIST+AOIs]')
