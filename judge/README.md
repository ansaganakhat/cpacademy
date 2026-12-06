# Online Judge (тегін, өз компьютеріңде)

Dedicated Linux VM (Linux VM on a Windows workstation is fine), Docker Engine or rootless Docker, Python 3.10+. Do not use a production university server or a host with valuable files. Do not expose Docker sockets or give the containers privileged access. Docker isolation reduces but does not eliminate risk.

```bash
docker pull python:3.12-slim
docker pull gcc:14
python3 judge/runner.py
```

Сайтта coach аккаунтымен кіріп, Judge кілтін жаса. Терминалда сұралғанда енгіз; файлға не GitHub-қа жазба. Тексеруші компьютер қосылып тұрғанда ғана есептер орындалады. Python және C++17 кодтары Docker-де орындалады. Қабылдау шегі күніне әр студентке 30 жіберілім, бір мезетте 2 кезек. Жіберілген код бағаланғаннан кейін базадан өшіріледі; verdict тарихы сақталады.

SAMPLE_OK = берілген ашық мысалдардан өтті; WA = шығыс қате; CE = C++ компиляция қатесі; TLE = уақыт/ресурс лимиті; RE = орындалу қатесі. Бұл толық hidden-test judge емес. Күрделі олимпиадалық есептер үшін Codeforces/CSES judge қолдан. Docker image tags оператор жаңартқанда өзгеруі мүмкін; production үшін тексерілген image digest бекіт. Runner-дің нақты Docker интеграциясы бұл өзгеріс кезінде іске қосылған жоқ.
