# ICT-413 연구실 3D 뷰어

연구실 배치안(v0 ~ v13)을 브라우저에서 돌려 볼 수 있는 3D 뷰어입니다.
GitHub Pages: https://snuhcs.github.io/ict-413/

- `index.html` — three.js 뷰어 (버전 선택 ◀ ▶ / ← →, 주소 끝 `#lab-v13` 처럼 버전 지정)
- `model/<버전>/` — Sweet Home 3D에서 내보낸 OBJ/MTL + `tags.json`
- `build_models.py` — `.sh3d` → 모델 변환 (로컬 Sweet Home 3D MCP 필요)
