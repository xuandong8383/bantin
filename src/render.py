#!/usr/bin/env python3
"""Tạo carousel 9:16 từ stories.json.
Dùng: python3 -I render.py <stories.json> <thư_mục_ra> [--png]
Ra: review.html (trang duyệt gộp mọi tin) và mỗi tin một thư mục <id>/ gồm
slide-XX.png (1080x1920), loi-doc.txt, caption.txt, nguon.txt."""
import json, sys, os, subprocess, html, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from illos import ILL
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # gốc kho bantin (img/ nằm ở đó)

CH = {"bds": "thị trường", "phongthuy": "phong thuỷ", "oto": "ô tô"}
CHNAME = {"bds": "Tin tức BĐS", "phongthuy": "Phong thuỷ", "oto": "Ô tô"}
FONT = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@500;600;700;800&family=Be+Vietnam+Pro:wght@400;500;600;700&display=swap">'
CSS = """
.card{flex:none;width:360px;height:640px;border-radius:18px;background:linear-gradient(180deg,#fff 0%,#fff 52%,#F5E4E7 100%);color:#141414;padding:26px 26px 22px;display:flex;flex-direction:column;font-family:Montserrat,Arial,sans-serif;overflow:hidden}
.top{display:flex;justify-content:space-between;font-weight:700;font-size:12px;letter-spacing:.02em;color:#3a3a3a;text-transform:uppercase}
.top b{color:#8B1A2B}
.tag{align-self:flex-start;background:#8B1A2B;color:#fff;font-weight:800;font-size:17px;padding:6px 14px;border-radius:7px;margin-top:22px;text-transform:uppercase}
.card h2{font-size:27px;line-height:1.12;font-weight:800;margin:13px 0 14px;text-wrap:balance}
.card h2 em{font-style:normal;color:#8B1A2B}
.pic{border-radius:14px;overflow:hidden;aspect-ratio:16/9;box-shadow:0 6px 18px rgba(0,0,0,.14);flex:none}
.pic svg{display:block;width:100%;height:100%}
.card ul{margin:16px 0 0;padding-left:18px;font-size:16.5px;line-height:1.38;font-weight:500}
.card li{margin-bottom:9px}.card li::marker{color:#8B1A2B}
.card li b{color:#8B1A2B;font-weight:800}
.hook{font-weight:800;color:#8B1A2B;font-size:19px;line-height:1.2;margin:7px 0 0}
.next{align-self:flex-end;margin:11px 22px 0 0;background:#141414;color:#fff;font-weight:700;font-size:14px;padding:6px 14px;border-radius:999px}
.lead{font-size:17px;line-height:1.4;font-weight:500;margin:16px 0 0;color:#333}
.cover h2{font-size:34px;margin-top:20px}
.end{background:linear-gradient(180deg,#8B1A2B,#5E0F1C);color:#fff}
.end .top{color:#f3d9dd}.end .top b{color:#fff}
.end .tag{background:#fff;color:#8B1A2B}
.end h2 em,.end li b,.end .hook{color:#FFD7DD}.end li::marker{color:#fff}.end .lead{color:#f3d9dd}
.card.ch-phongthuy{position:relative;background:radial-gradient(circle at 50% 28%,#3E1E6B 0%,#1C0F38 55%,#0B0618 100%);color:#F5EBD7}
.card.ch-phongthuy::before{content:"";position:absolute;inset:9px;border:1px solid rgba(232,193,112,.55);border-radius:12px;pointer-events:none}
.card.ch-phongthuy::after{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(1.2px 1.2px at 12% 18%,#fff8 50%,transparent 51%),radial-gradient(1px 1px at 84% 12%,#fff9 50%,transparent 51%),radial-gradient(1.4px 1.4px at 70% 46%,#F6DFA0aa 50%,transparent 51%),radial-gradient(1px 1px at 22% 62%,#fff7 50%,transparent 51%),radial-gradient(1.3px 1.3px at 90% 78%,#F6DFA099 50%,transparent 51%),radial-gradient(1px 1px at 8% 88%,#fff6 50%,transparent 51%)}
.card.ch-phongthuy>*{position:relative;z-index:1}
.ch-phongthuy .top{color:#CDBFE6}.ch-phongthuy .top b{color:#E8C170}
.ch-phongthuy .tag{background:linear-gradient(90deg,#B8862F,#F6DFA0,#C99A3B);color:#1A0E33;box-shadow:0 0 16px rgba(232,193,112,.45)}
.ch-phongthuy h2{color:#FBF4E6}
.ch-phongthuy h2 em,.ch-phongthuy li b,.ch-phongthuy .hook{color:#F0C96E;text-shadow:0 0 12px rgba(232,193,112,.55)}
.ch-phongthuy .pic{box-shadow:0 0 0 1.5px #E8C170,0 0 26px rgba(232,193,112,.38)}
.ch-phongthuy li{color:#E6DCF2}.ch-phongthuy li::marker{color:#E8C170}
.ch-phongthuy .lead{color:#D9CFEA}
.ch-phongthuy .next{background:linear-gradient(90deg,#C99A3B,#F6DFA0);color:#1A0E33;box-shadow:0 0 14px rgba(232,193,112,.5)}
.card.ch-phongthuy.end{background:radial-gradient(circle at 50% 40%,#5A2A8A 0%,#24104A 50%,#08040F 100%)}
.ch-phongthuy.end .top,.ch-phongthuy.end .top b{color:#E8C170}
.ch-phongthuy.end h2 em,.ch-phongthuy.end li b,.ch-phongthuy.end .hook{color:#F6DFA0}.ch-phongthuy.end li::marker{color:#E8C170}.ch-phongthuy.end .lead{color:#E6DCF2}
.pic.photo{position:relative;background:#222}
.pic.photo img{display:block;width:100%;height:100%;object-fit:cover}
.pic .cred{position:absolute;right:6px;bottom:5px;max-width:92%;font-size:7.5px;line-height:1.2;color:#fff;background:rgba(0,0,0,.45);padding:2px 5px;border-radius:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:500}
.ch-phongthuy .pic.photo img{filter:sepia(.35) saturate(1.25) contrast(1.06) brightness(.92)}
.ch-phongthuy .pic.photo::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 50% 35%,rgba(246,223,160,.18),rgba(74,35,128,.35) 60%,rgba(11,6,24,.6));mix-blend-mode:multiply;pointer-events:none}
.ch-phongthuy .pic.photo::before{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 50% 30%,rgba(246,223,160,.25),transparent 55%);mix-blend-mode:screen;pointer-events:none;z-index:1}
.ch-phongthuy .pic .cred{z-index:2}
/* BĐS luxury (anh duyệt 09/12): nền đen than, vàng champagne, chữ Be Vietnam Pro to cho khách 35–60 */
.card.ch-bds,.card.ch-bds.end{position:relative;background:#0B0B0C;color:#F2ECE0;font-family:'Be Vietnam Pro',Arial,sans-serif;padding:0 24px 26px}
.card.ch-bds:not(:has(.pic)){background:radial-gradient(ellipse at 65% 18%,rgba(200,169,106,.22),transparent 50%),#0B0B0C}
.card.ch-bds::before{content:"";position:absolute;inset:12px;border:1px solid rgba(200,169,106,.45);border-radius:8px;pointer-events:none;z-index:3}
.card.ch-bds>*{position:relative;z-index:1}
.ch-bds .top,.ch-bds.end .top{position:absolute;top:24px;left:26px;right:26px;z-index:2;font-size:13px;letter-spacing:.02em;text-transform:none;color:#E8DCC0;font-weight:600}
.ch-bds .top b,.ch-bds.end .top b{color:#E6C887}
.ch-bds .pic{position:absolute;inset:0 0 auto 0;height:50%;border-radius:0;aspect-ratio:auto;box-shadow:none;z-index:0;background:radial-gradient(ellipse at 65% 35%,rgba(200,169,106,.28),transparent 55%),linear-gradient(160deg,#2A2621 0%,#15130F 60%,#0B0B0C 100%)}
.ch-bds .pic svg{display:none}
.ch-bds .pic::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(11,11,12,.55) 0%,rgba(11,11,12,0) 24%,rgba(11,11,12,0) 50%,#0B0B0C 100%);pointer-events:none}
.ch-bds .pic .cred{z-index:2;bottom:auto;top:52px;right:20px}
.ch-bds>div[style*="flex:1"]{display:none}
.ch-bds .tag,.ch-bds.end .tag{margin-top:auto;align-self:flex-start;font-size:13px;color:#0B0B0C;background:#D9B977;font-weight:700;padding:5px 12px;border-radius:4px;text-transform:none;box-shadow:none}
.card.ch-bds h2,.ch-bds.cover h2{font-family:'Be Vietnam Pro',Arial,sans-serif;font-weight:700;font-size:28px;line-height:1.25;color:#fff;margin:12px 0 0}
.ch-bds h2 em,.ch-bds.end h2 em{color:#E6C887}
.ch-bds .big{font-size:56px;line-height:1.1;color:#E6C887;font-weight:700;margin:8px 0 2px}
.ch-bds .bigl{font-size:15px;color:#E8DCC0;font-weight:500}
.ch-bds .lead,.ch-bds.end .lead{margin-top:12px;font-size:17px;line-height:1.55;color:#F2ECE0}
.ch-bds ul{margin:14px 0 0;padding-left:20px;font-size:17px;line-height:1.5;font-weight:400;color:#F2ECE0}
.ch-bds li{margin-bottom:8px}.ch-bds li::marker,.ch-bds.end li::marker{color:#D9B977}
.ch-bds li b,.ch-bds.end li b{color:#E6C887;font-weight:700}
.ch-bds .hook,.ch-bds.end .hook{font-size:16px;font-weight:600;line-height:1.4;color:#E6C887;margin:14px 0 0;padding-top:12px;border-top:1px solid rgba(200,169,106,.25)}
.ch-bds .next{margin:10px 0 0;background:linear-gradient(90deg,#C9A35F,#E8CC8E);color:#0B0B0C;font-size:14px;font-weight:700;padding:8px 14px;border-radius:4px}
/* Ô tô xe sang (anh duyệt 09/12): đen graphite, ánh bạc platinum */

.card.oto{display:block;width:360px;height:640px;padding:0;position:relative;overflow:hidden;background:#07090C;color:#E9EDF2;font-family:'Be Vietnam Pro',Arial,sans-serif}
.oto .photo{position:absolute;inset:0 0 auto 0;height:52%;background:radial-gradient(ellipse at 30% 75%,rgba(160,180,205,.30),transparent 55%),linear-gradient(170deg,#262B33 0%,#12151A 60%,#07090C 100%)}
.oto .photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(.85) contrast(1.05)}
.oto .photo .ph{display:none;position:absolute;left:50%;top:44%;transform:translate(-50%,-50%);border:1px dashed rgba(220,227,234,.5);color:rgba(233,237,242,.75);font-size:10px;padding:10px 14px;text-align:center;line-height:1.6}
.oto .photo::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(7,9,12,.65) 0%,rgba(7,9,12,0) 24%,rgba(7,9,12,0) 52%,#07090C 100%)}
.oto .ocred{position:absolute;right:16px;top:98px;z-index:3;font-size:7.5px;color:#fff;background:rgba(0,0,0,.45);padding:2px 5px;border-radius:4px;max-width:80%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.oto .otop{position:absolute;top:22px;left:22px;right:22px;display:flex;justify-content:space-between;align-items:center;z-index:2;font-size:13px;font-weight:600;color:#DCE3EA}
.oto .otop b{color:#fff;font-weight:800}
.oto .pg{border:1px solid rgba(220,227,234,.45);border-radius:20px;padding:3px 10px;font-size:12px;background:rgba(7,9,12,.35)}
.oto .model{position:absolute;left:22px;top:62px;z-index:2;font-size:13px;font-weight:700;color:#fff;background:rgba(7,9,12,.6);border-left:3px solid #C7D0DA;padding:4px 10px}
.oto .body{position:absolute;left:22px;right:22px;bottom:24px;z-index:2;display:flex;flex-direction:column}
.oto .otag{align-self:flex-start;font-size:13px;font-weight:700;color:#07090C;background:linear-gradient(90deg,#AEB8C4,#F1F4F7 50%,#AEB8C4);padding:5px 12px;border-radius:3px;margin-bottom:12px}
.oto h2.oh{font-family:'Be Vietnam Pro',Arial,sans-serif;font-weight:700;font-size:28px;line-height:1.25;color:#fff;text-wrap:balance;margin:0}
.oto h2.oh em,.oto .obig{font-style:normal;background:linear-gradient(180deg,#FFFFFF 0%,#C9D2DC 55%,#8E99A6 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
.oto h2.oh em{font-weight:800}
.oto .olead{margin-top:12px;font-size:17px;line-height:1.55;color:#E3E8EE}
.oto ul.oul{list-style:none;padding:0;margin:12px 0 0;display:grid;gap:9px}
.oto ul.oul li{font-size:17px;line-height:1.5;color:#E3E8EE;padding-left:18px;position:relative;margin:0}
.oto ul.oul li::before{content:"";position:absolute;left:0;top:7px;width:4px;height:14px;background:#C7D0DA;border-radius:2px}
.oto ul.oul li b{color:#fff;font-weight:700}
.oto .obig{font-size:54px;line-height:1.08;font-weight:800;margin:6px 0 2px}
.oto .obigl{font-size:15px;color:#C9D2DC;font-weight:500}
.oto .spec{display:grid;grid-template-columns:repeat(3,1fr);margin-top:14px;border-top:1px solid rgba(220,227,234,.3);border-bottom:1px solid rgba(220,227,234,.3)}
.oto .spec div{padding:10px 4px;text-align:center}
.oto .spec div+div{border-left:1px solid rgba(220,227,234,.2)}
.oto .spec b{display:block;font-size:22px;font-weight:800;color:#fff}
.oto .spec span{font-size:13px;color:#AEB8C4}
.oto .foot{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:16px}
.oto .ohook{font-size:16px;font-weight:600;line-height:1.4;color:#fff;max-width:62%}
.oto .onext{font-size:14px;font-weight:700;color:#07090C;background:#F1F4F7;padding:8px 14px;border-radius:24px;white-space:nowrap}
.oto .photo:not(:has(img)){background:radial-gradient(ellipse at 30% 75%,rgba(160,180,205,.30),transparent 55%),linear-gradient(170deg,#262B33 0%,#12151A 60%,#07090C 100%)}
.oto .noi{margin-top:12px;font-size:15px;color:#C9D2DC;font-weight:600}
/* THẺ MỞ ĐẦU cuốn hút (09/12): ảnh tràn cả thẻ, tiêu đề to, chữ nằm dưới */
.card.cover:has(.pic.photo)>div[style*="flex:1"]{display:none}
.ch-bds.cover .pic.photo{height:100%}
.ch-bds.cover .pic.photo::after{background:linear-gradient(180deg,rgba(11,11,12,.55) 0%,rgba(11,11,12,0) 18%,rgba(11,11,12,.05) 40%,rgba(11,11,12,.85) 64%,#0B0B0C 82%)}
.ch-bds.cover:has(.pic.photo) h2{font-size:35px;line-height:1.18;text-shadow:0 2px 18px rgba(0,0,0,.6)}
.ch-bds.cover:has(.pic.photo) .tag{font-size:14px}
.ch-phongthuy.cover:has(.pic.photo){padding-bottom:28px}
.ch-phongthuy.cover .pic.photo{position:absolute;inset:0;border-radius:0;aspect-ratio:auto;box-shadow:none;z-index:0}
.ch-phongthuy.cover .pic.photo::after{background:linear-gradient(180deg,rgba(11,6,24,.55) 0%,rgba(28,15,56,.05) 22%,rgba(28,15,56,.2) 42%,rgba(20,10,42,.9) 64%,#0B0618 84%);mix-blend-mode:normal}
.ch-phongthuy.cover .pic .cred{bottom:auto;top:44px;right:18px}
.ch-phongthuy.cover:has(.pic.photo) .tag{margin-top:auto}
.ch-phongthuy.cover:has(.pic.photo) h2{font-size:35px;line-height:1.15;text-shadow:0 2px 18px rgba(0,0,0,.7)}
.ch-phongthuy.cover:has(.pic.photo) .lead{font-size:17px}
.card.cover .next{font-size:15px;padding:9px 18px}
.oto.cover .photo{height:100%}
.oto.cover .photo::after{background:linear-gradient(180deg,rgba(7,9,12,.6) 0%,rgba(7,9,12,0) 18%,rgba(7,9,12,.05) 40%,rgba(7,9,12,.85) 64%,#07090C 82%)}
.oto.cover h2.oh{font-size:35px;line-height:1.18;text-shadow:0 2px 18px rgba(0,0,0,.6)}
/* VÙNG AN TOÀN TIKTOK (09/12): chừa trên 54px (thanh Đang follow/Dành cho bạn), phải 50px (cột tim, bình luận, chia sẻ), dưới 150px (tên kênh, caption, nhạc, chấm trang). Ảnh vẫn tràn, chỉ chữ né. */
.card.ch-bds,.card.ch-bds.end{padding:0 50px 150px 24px}
.ch-bds .top,.ch-bds.end .top{top:56px;right:26px}
.ch-bds .pic .cred{top:84px}
.card.ch-phongthuy{padding:56px 50px 150px 26px}
.ch-phongthuy.cover:has(.pic.photo){padding-bottom:150px}
.ch-phongthuy.cover .pic .cred{top:84px}
.oto .otop{top:56px;right:22px}
.oto .model{top:94px}
.oto .ocred{top:130px}
.oto .body{right:50px;bottom:150px}
.oto .ohook{max-width:60%}
.ch-phongthuy:not(.cover) .pic.photo{position:absolute;inset:0 0 auto 0;height:44%;border-radius:0;aspect-ratio:auto;box-shadow:none;z-index:0}
.ch-phongthuy:not(.cover) .pic.photo::after{background:linear-gradient(180deg,rgba(11,6,24,.55) 0%,rgba(28,15,56,0) 25%,rgba(28,15,56,.1) 60%,#1C0F38 100%);mix-blend-mode:normal}
.ch-phongthuy:not(.cover) .pic .cred{bottom:auto;top:84px;right:18px}
.ch-phongthuy:has(.pic.photo)>div[style*="flex:1"]{display:none}
.ch-phongthuy:has(.pic.photo) .tag{margin-top:auto}
.ch-phongthuy .next{margin-right:0}
.ch-bds .big{font-size:46px;margin:4px 0 0}
.ch-bds:not(.cover) .pic{height:40%}
.ch-bds:not(.cover) .pic::after{background:linear-gradient(180deg,rgba(11,11,12,.6) 0%,rgba(11,11,12,0) 30%,rgba(11,11,12,.35) 70%,#0B0B0C 100%)}
.ch-bds.cover .pic.photo::after{background:linear-gradient(180deg,rgba(11,11,12,.6) 0%,rgba(11,11,12,0) 14%,rgba(11,11,12,.3) 30%,rgba(11,11,12,.88) 48%,#0B0B0C 62%)}
.ch-phongthuy:not(.cover) .pic.photo{height:38%}
.ch-phongthuy:not(.cover) .pic.photo::after{background:linear-gradient(180deg,rgba(11,6,24,.7) 0%,rgba(28,15,56,.1) 30%,rgba(28,15,56,.4) 70%,#1C0F38 100%)}
.ch-phongthuy.cover .pic.photo::after{background:linear-gradient(180deg,rgba(11,6,24,.65) 0%,rgba(28,15,56,.05) 16%,rgba(28,15,56,.35) 32%,rgba(20,10,42,.9) 50%,#0B0618 64%)}
.oto:not(.cover) .photo{height:42%}
.oto.cover .photo::after{background:linear-gradient(180deg,rgba(7,9,12,.65) 0%,rgba(7,9,12,0) 14%,rgba(7,9,12,.3) 30%,rgba(7,9,12,.88) 48%,#07090C 62%)}
.card .top,.oto .otop{text-shadow:0 1px 6px rgba(0,0,0,.8)}
/* TIKTOK v7 (09/12): bỏ số trang; thanh trên TikTok che ~90px nên nhãn + nguồn ảnh xuống 98px; nội dung bám đáy, né 150px dưới, 50px phải. Thẻ cuối có câu mời follow nhẹ. */
.ch-bds .top,.ch-bds.end .top{top:98px;right:56px;left:24px}
.ch-bds .pic .cred,.ch-phongthuy.cover .pic .cred,.ch-phongthuy:not(.cover) .pic .cred{top:100px;right:56px;max-width:46%}
.card.ch-phongthuy{padding-top:92px}
.card:not(.cover) .top,.oto:not(.cover) .otop{display:none}
.oto .otop{top:98px;right:56px}
.oto .ocred{top:100px;right:56px;max-width:46%}
.oto .model{top:126px}
.fol{display:flex;align-items:center;gap:8px;margin-top:12px;font-size:14px;font-weight:700;line-height:1.3;padding:8px 12px;border-radius:10px;align-self:stretch}
.fol i{font-style:normal;flex:none;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;font-size:17px;font-weight:800}
.ch-bds .fol{background:rgba(217,185,119,.14);border:1px solid rgba(217,185,119,.5);color:#F2ECE0}.ch-bds .fol i{background:#D9B977;color:#0B0B0C}
.ch-phongthuy .fol{background:rgba(232,193,112,.12);border:1px solid rgba(232,193,112,.5);color:#F6DFA0}.ch-phongthuy .fol i{background:#E8C170;color:#1C0F38}
.ch-bds:has(.big) h2{font-size:25px}.ch-bds .big{font-size:40px}
.end:has(.fol) .hook{margin-top:8px;padding-top:8px}
.oto .fol{background:rgba(199,208,218,.12);border:1px solid rgba(199,208,218,.45);color:#E9EEF3}.oto .fol i{background:#C7D0DA;color:#07090C}

/* 09/12 anh bỏ nguồn ảnh trên thẻ (Pixabay không bắt buộc ghi nguồn; nguồn vẫn lưu trong nguon.txt) */
.pic .cred,.oto .ocred{display:none!important}

/* 09/12 anh bỏ khung viền mảnh trong thẻ */
.card.ch-bds::before,.card.ch-phongthuy::before{display:none!important}

/* 09/12 anh bỏ nhãn giai đoạn (Mở đầu, Nút thắt...) để khách không đọc thấy */
.card .tag,.oto .otag{display:none!important}
.card.ch-bds h2,.card.ch-bds.cover h2,.card.ch-bds.end h2{margin-top:auto!important}
.card.ch-phongthuy:has(.pic.photo) h2{margin-top:auto!important}
/* 02/01: thẻ mở đầu xe: ảnh nằm nửa trên, lớp phủ nhẹ hơn, để xe không bị chữ che */
.card.oto.cover .photo{bottom:auto!important;height:46%!important}.card.oto.cover .photo img{height:100%!important;object-position:50% 50%}
.card.oto.cover .photo::after{background:linear-gradient(180deg,rgba(7,9,12,.5) 0%,rgba(7,9,12,0) 22%,rgba(7,9,12,0) 50%,rgba(7,9,12,.75) 78%,#07090C 100%)}
.card table.bang{width:100%;border-collapse:collapse;margin:4px 0 0;font-size:14.5px;line-height:1.22}
.bang th{text-align:left;font-size:13px;font-weight:700;padding:5px 6px 6px 0;border-bottom:1.5px solid rgba(232,193,112,.6);color:#F0C96E}
.bang td{padding:6px 6px 6px 0;border-bottom:1px solid rgba(232,193,112,.2);color:#F5EBD7;font-weight:500;vertical-align:top}
.bang td,.bang th{white-space:nowrap}.bang td:first-child{font-weight:700}
.card:has(.bang) h2{font-size:24px;margin:8px 0 8px}

"""

FOLLOW = {"bds": "Follow để đọc góc nhìn tài sản thấp tầng mỗi ngày", "phongthuy": "Follow để đọc phong thuỷ thực tế cho biệt thự", "oto": "Follow để bàn tiếp chuyện xe sang, góc nhìn người dùng thật"}
def fol(st, i, n):
    return f'<div class="fol"><i>+</i><span>{html.escape(FOLLOW.get(st["channel"], ""))}</span></div>' if i == n - 1 else ""

def card_oto(st, s, i, n):
    e = html.escape
    img = ""
    if s.get("img") and os.path.exists(os.path.join(BASE, s["img"])):
        import base64
        img = '<img alt="" src="data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(BASE, s["img"]), "rb").read()).decode() + '">'
    p = [f'<article class="card oto ch-oto {s.get("style","") if s.get("style") in ("end","cover") else ""}"><div class="photo">{img}</div>']
    if img and s.get("credit"): p.append(f'<span class="ocred">Ảnh: {e(s["credit"])}</span>')
    p.append(f'<div class="otop"><span>Chuyện <b>xe sang</b></span></div>')
    if s.get("model"): p.append(f'<div class="model">{e(s["model"])}</div>')
    p.append(f'<div class="body"><span class="otag">{e(s["tag"])}</span><h2 class="oh">{s["h"]}</h2>')
    if s.get("spec"): p.append('<div class="spec">' + "".join(f'<div><b>{e(v)}</b><span>{e(l)}</span></div>' for v, l in s["spec"][:3]) + '</div>')
    if s.get("big"): p.append(f'<div class="obig">{e(s["big"])}</div>' + (f'<div class="obigl">{e(s.get("bigl",""))}</div>' if s.get("bigl") else ""))
    if s.get("lead"): p.append(f'<p class="olead">{e(s["lead"])}</p>')
    if s.get("li"): p.append('<ul class="oul">' + "".join(f'<li><b>{e(k)}</b> {e(t)}</li>' for k, t in s["li"]) + '</ul>')
    if s.get("note"): p.append(f'<div class="noi">{e(s["note"])}</div>')
    p.append(fol(st, i, n))
    p.append(f'<div class="foot"><span class="ohook">{e("" if i == n - 1 and "theo dõi" in s.get("hook","").lower() else s.get("hook",""))}</span>' + ('<span class="onext">Lướt tiếp ›</span>' if i < n - 1 else '') + '</div></div></article>')
    return "".join(p)

def card(st, s, i, n):
    if st["channel"] == "oto": return card_oto(st, s, i, n)
    lab = CH.get(st["channel"], "thị trường")
    p = [f'<article class="card ch-{st["channel"]} {s.get("style","")}"><div class="top"><span>Chuyện <b>{html.escape(lab)}</b></span></div>',
         f'<span class="tag">{html.escape(s["tag"])}</span><h2>{s["h"]}</h2>']
    if s.get("img") and os.path.exists(os.path.join(BASE, s["img"])):
        import base64
        b64 = base64.b64encode(open(os.path.join(BASE, s["img"]), "rb").read()).decode()
        cr = f'<span class="cred">Ảnh: {html.escape(s.get("credit",""))}</span>' if s.get("credit") else ""
        p.append(f'<div class="pic photo"><img alt="" src="data:image/jpeg;base64,{b64}">{cr}</div>')
    elif s.get("pic") in ILL: p.append(f'<div class="pic">{ILL[s["pic"]]}</div>')
    if s.get("big"): p.append(f'<div class="big">{html.escape(s["big"])}</div>' + (f'<div class="bigl">{html.escape(s.get("bigl",""))}</div>' if s.get("bigl") else ""))
    if s.get("lead"): p.append(f'<p class="lead">{html.escape(s["lead"])}</p>')
    if s.get("li"): p.append("<ul>" + "".join(f'<li><b>{html.escape(k)}</b> {html.escape(t)}</li>' for k, t in s["li"]) + "</ul>")
    if s.get("bang"): p.append('<table class="bang"><thead><tr>' + "".join(f"<th>{html.escape(x)}</th>" for x in s["bang"]["cot"]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{html.escape(x)}</td>" for x in r) + "</tr>" for r in s["bang"]["hang"]) + "</tbody></table>")
    p.append('<div style="flex:1"></div>')
    if s.get("hook") and not (i == n - 1 and "theo dõi" in s["hook"].lower()): p.append(f'<p class="hook">{html.escape(s["hook"])}</p>')
    p.append(fol(st, i, n))
    if i < n - 1: p.append('<span class="next">Lướt tiếp →</span>')
    p.append("</article>")
    return "".join(p)

def review(data):
    out = []
    for k, st in enumerate(data["stories"], 1):
        n = len(st["slides"])
        cards = "".join(card(st, s, i, n) for i, s in enumerate(st["slides"]))
        rows = "".join(f'<li><b>{i}/{n}</b> {html.escape(s.get("v",""))}</li>' for i, s in enumerate(st["slides"], 1))
        src = " · ".join(f'<a href="{html.escape(u)}">{html.escape(t)}</a>' for t, u in st.get("sources", []))
        out.append(f'''<section class="story" id="tin-{k}"><h2 class="sh"><span class="num">Tin {k}</span> {html.escape(CHNAME.get(st["channel"],""))}: {html.escape(st["title"])}</h2>
<div class="strip" tabindex="0">{cards}</div>
<details><summary>Lời đọc, caption và nguồn</summary><ol class="v">{rows}</ol>
<p><b>Caption:</b> {html.escape(st.get("caption",""))}</p><p><b>Nguồn:</b> {src or "Nội dung kiến thức, không trích báo"}</p></details></section>''')
    nav = " ".join(f'<a href="#tin-{k}">Tin {k}</a>' for k in range(1, len(data["stories"]) + 1))
    return f'''<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bản tin chờ duyệt {data["date"]}</title>
<meta name="claude:search" content="Trang duyệt bản tin hằng ngày dạng carousel dọc 9:16 cho ba kênh tin tức bất động sản, phong thuỷ và ô tô. Mỗi tin là một dải thẻ lướt ngang kèm lời đọc, caption và nguồn để người duyệt chọn tin nào được lưu.">
{FONT}<style>
:root{{color-scheme:light dark;--bg:light-dark(#EDE7E8,#151214);--ink:light-dark(#141414,#F3EDEE);--soft:light-dark(#5A4E51,#C9BDC0)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Montserrat,Arial,sans-serif;overflow-x:clip}}
header{{padding:28px max(5vw,16px) 4px}}header h1{{font-size:clamp(24px,3vw,34px);line-height:1.1;margin:0 0 6px}}header p{{margin:0 0 8px;color:var(--soft);max-width:72ch}}
.nav{{display:flex;flex-wrap:wrap;gap:8px}}.nav a{{background:#141414;color:#fff;text-decoration:none;font-weight:700;padding:10px 16px;border-radius:999px;font-size:14px}}
.story{{padding:18px 0 8px}}.sh{{font-size:20px;margin:0;padding:0 max(5vw,16px)}}.num{{background:#8B1A2B;color:#fff;padding:2px 10px;border-radius:6px;margin-right:6px}}
.strip{{display:flex;gap:16px;overflow-x:auto;scroll-snap-type:x mandatory;padding:12px max(5vw,16px) 16px;scroll-padding-inline:max(5vw,16px)}}
.strip .card{{scroll-snap-align:start;box-shadow:0 10px 30px rgba(60,10,20,.18)}}
details{{margin:0 max(5vw,16px);max-width:900px}}summary{{cursor:pointer;font-weight:700;min-height:44px;display:flex;align-items:center}}.v{{padding-left:0;list-style:none}}.v li{{margin-bottom:6px}}details a{{color:inherit}}
{CSS}</style></head><body>
<header><h1>Bản tin chờ duyệt · {data["date"]}</h1><p>Lướt ngang từng tin để xem. Anh trả lời trong chat số tin muốn duyệt, ví dụ “duyệt 1, 3, 4”. Tin được duyệt sẽ lưu thành thư mục ảnh 1080×1920 kèm lời đọc và caption trên máy anh. Ảnh trong thẻ là ảnh thật có giấy phép mở, nguồn ghi ở góc ảnh.</p><nav class="nav">{nav}</nav></header>
{"".join(out)}</body></html>'''

def slide_page(st, s, i, n):
    return f'<!DOCTYPE html><html><head><meta charset="utf-8">{FONT}<style>html,body{{margin:0;width:360px;height:640px;overflow:hidden}}*{{box-sizing:border-box}}{CSS}.card{{border-radius:0}}</style></head><body>{card(st,s,i,n)}</body></html>'

def chrome():
    for c in ("google-chrome", "chromium", "chromium-browser"):
        if subprocess.run(["which", c], capture_output=True).returncode == 0: return c
    sys.exit("Không tìm thấy Chrome")

def main():
    src, outdir = sys.argv[1], sys.argv[2]
    data = json.load(open(src, encoding="utf-8"))
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, "review.html"), "w", encoding="utf-8").write(review(data))
    if "--png" not in sys.argv: return
    ch = chrome(); tmp = tempfile.mkdtemp()
    for k, st in enumerate(data["stories"], 1):
        d = os.path.join(outdir, f'tin-{k}-{st["channel"]}'); os.makedirs(d, exist_ok=True)
        n = len(st["slides"])
        for i, s in enumerate(st["slides"]):
            f = os.path.join(tmp, f"{k}-{i}.html"); open(f, "w", encoding="utf-8").write(slide_page(st, s, i, n))
            subprocess.run([ch, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--window-size=360,640",
                            "--force-device-scale-factor=3", "--virtual-time-budget=4000", f"--screenshot={d}/slide-{i+1:02d}.png", "file://" + f],
                           capture_output=True, timeout=90)
        with open(f"{d}/loi-doc.txt", "w", encoding="utf-8") as fh:
            fh.write("\n\n".join(f"[{i}/{n}] {s.get('v','')}" for i, s in enumerate(st["slides"], 1)))
        with open(f"{d}/caption.txt", "w", encoding="utf-8") as fh:
            fh.write(st.get("caption", "") + "\n\n" + " ".join(st.get("hashtags", [])))
        with open(f"{d}/nguon.txt", "w", encoding="utf-8") as fh:
            fh.write("\n".join(f"{t}: {u}" for t, u in st.get("sources", [])) or "Nội dung kiến thức, không trích báo.")
            cr = [f"Thẻ {i}: {s['credit']} ({s.get('imgsrc','')})" for i, s in enumerate(st["slides"], 1) if s.get("credit")]
            if cr: fh.write("\n\nẢNH (giấy phép mở, khi đăng nên ghi nguồn ở caption hoặc bình luận):\n" + "\n".join(cr))
        print("xong", d)

if __name__ == "__main__": main()
