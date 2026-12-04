# Google Play Games Mirror

Dev dùng `com.google.play.games` 2.3.0 từ registry RiseOn. Mirror phục vụ dependency đã review cho Auth, lấy unitypackage chính chủ và kiểm SHA-256 đã ghim trong approved-sources.json trước khi đóng lại UPM. Mirror chỉ phục vụ các version được duyệt trong danh sách này; không tự nâng SDK.

## Cài đặt

Dev khai registry RiseOn `https://upm.riseongamestudio.com` với scope `com.google.play.games` và OpenUPM `https://package.openupm.com` với scope `com.google`. Dev thêm `"com.google.play.games": "2.3.0"` vào dependencies; EDM4U 1.2.182 được lấy qua OpenUPM, không import thêm bản EDM4U từ unitypackage.

## Nguồn và license

Maintainer lấy package con `Assets/GooglePlayGames/com.google.play.games` từ [release v2.3.0 chính chủ](https://github.com/playgameservices/play-games-plugin-for-unity/releases/tag/v2.3.0). Parser giữ nguyên mọi byte asset, meta/GUID trong package con; bổ sung nguyên byte LICENSE từ cùng commit tag chính chủ; không đưa EDM4U đính kèm ở ngoài package con vào UPM. Nguồn 2.3.0 có SHA-256 `1b0ecc5e2fd5437e1c26863f63367f5c983452afc4eeae8a1e5dcaa07b9e7518`. Tarball có container xác định; mã SDK giữ license Apache-2.0 và điều khoản dịch vụ Google, không đổi thành license của producer.

## Vận hành

Maintainer chạy `python bootstrap.py`, `python -B -m unittest discover -s tests -v` và `python mirror.py --dry-run` trước Actions > Mirror. Producer giữ asset đã phục vụ bất biến, kiểm uploaded/size/digest bằng bytes tải lại và lưu receipt. Registry maintainer duyệt mapping trong UPM sources.json và xác minh packument/dist trước phát hành consumer. `INDEX_REQUESTED` chỉ là yêu cầu; chưa xác nhận served.

Maintainer thêm source mới vào approved-sources.json sau review, giữ URL HTTPS chính chủ và SHA-256. Offline fixture kiểm container, byte/meta, identity, traversal, duplicate, license cùng producer contract của MirrorTemplate. Workflow Check chạy Windows/Linux; Mirror chạy thủ công, không tự nâng danh sách phiên bản.
