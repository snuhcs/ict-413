# ICT-413 연구실 3D 뷰어

연구실 배치안을 브라우저에서 돌려 볼 수 있는 3D 뷰어입니다.
GitHub Pages: https://snuhcs.github.io/ict-413/

- `index.html` — three.js 뷰어 (버전 선택 ◀ ▶ / ← →, 주소 끝 `#lab-v5` 처럼 버전 지정, 🚶 걸어 다니기: 1인칭 WASD·마우스, 창밖 산 풍경)
- `lab-v<N>.sh3d` — Sweet Home 3D 원본 (v1: 기존 최종안, v2: 교수님 피드백 반영안, v3: v2 + 문 앞 수납장 줄·입구 소파, v4·v5: v2·v3 에서 큰 책상 2개를 ㄱ자 책상으로)
- 휴대폰 서버 보관용 랙(서랍장 `휴대폰 서버 랙 (서랍+선반)`, 120×40.4×180 cm, 수납장B와 같은 모델)을 각 도면에 1개씩 추가: v1 우측 벽 수납장A 북쪽, v2·v4 아래쪽 벽 수납장 줄 왼쪽 끝(줄과 같은 방향; 수납장A·B·냉장고·미닫이 수납장은 오른쪽으로 120 cm 이동해 출입문 테두리와 34.5 cm 여유), v3·v5 우측 벽 수납장A 앞쪽(ㄴ자; 휴지통 35 cm 아래로 이동)
- `model/<버전>/` — 뷰어용 OBJ/MTL + `tags.json`, `model/manifest.json` 에 등록된 버전이 목록에 나옴
- `sh3d_to_obj.py` — `.sh3d` → 뷰어용 모델 변환 (Sweet Home 3D 없이 Python만으로)
- `build_models.py` — `.sh3d` → 모델 변환 (로컬 Sweet Home 3D MCP 필요, 옛 방식)

## 새 배치안 추가

1. Sweet Home 3D 에서 `lab-v1.sh3d` 등을 열어 고친 뒤 `lab-v6.sh3d` 처럼 새 이름으로 저장
2. 모델 변환 (벽·문·창문은 기존 v1 모델에서 그대로 가져오고, 가구만 새로 만든다)

   ```
   python sh3d_to_obj.py lab-v6.sh3d model/lab-v1/export.obj model/lab-v6
   ```

3. `model/manifest.json` 에 `{"id": "lab-v6", "label": "v6"}` 추가
4. 로컬 확인: `python -m http.server 8413` 후 http://localhost:8413/#lab-v6

벽·문·창문 위치를 바꾼 경우에는 Sweet Home 3D 의 "3D 보기 → OBJ 형식으로 내보내기"로 직접 내보내야 합니다.
