# 재빌드

필요한 것: Python 3.12 이상, Pillow, NumPy, keystone-engine(`pip install keystone-engine`), opencv-python, imageio-ffmpeg(FFmpeg), xdelta3, 원본 ISO(MD5 `23384e9d3dd6e28dba39231660d1fcad`), 글꼴(`docs/FONT_CREDITS.md`).

1. 원본 ISO를 `work/orig.iso`에 둡니다.
2. 파일 추출과 번역 입력 생성: `python tools/py/extract.py` → `work/ext`, `work/tr_in`
3. `text/ko_all.json`을 `work/tr_out`에 배치 파일로 나눠 넣고, `cd work && PYTHONUTF8=1 python ../tools/rewrap.py`로 줄바꿈 보정표(`work/tr_fix.json`)를 만듭니다.
4. 오프닝 동영상 자막: `python tools/mvsub.py psogc_j work/mvout/psogc_j.sfd`, `python tools/mvsub.py psogc_j2 work/mvout/psogc_j2.sfd` (psogc_j는 디스크 여유 공간 때문에 `MVBR=3200k`로 인코딩)
5. 빌드: `python tools/py/build.py "Phantasy Star Online Episode I & II Plus (Japan) (Korean).iso"`
6. xdelta: `xdelta3 -e -0 -S none -f -s work/orig.iso "<결과 ISO>" PSO_EP12Plus_KR_v1.10.xdelta`
7. (선택) 조정판: 5번 명령에 환경 변수 `TWEAK=1`을 주고 다른 이름으로 빌드한 뒤 `PSO_EP12Plus_KR_v1.10_Tweak.xdelta`를 만듭니다.
8. (선택) 다운로드 퀘스트: 백업 저장소의 `GPOE8P_PSO_Download_Quests` zip 5개(번호 없음, 2, 4, 9, 11)를 `work/dlq/zip`에, `text/quests_ko.json`을 `work/dlq/ko.json`으로, `text/quests.json`을 `work/dlq/quests.json`으로 두고 `python tools/py/dlquest.py`를 실행합니다. `work/dlq/out`에 GCI 파일과 변환 도구용 `quests.dat`이 생깁니다. 변환 도구는 `tools/dlquest`의 파일에 `quests.dat`을 더한 것입니다.
