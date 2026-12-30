# line-chat-to-pdf

Turn a **LINE chat history** text export (.txt) into clean, printable HTML, then save it as PDF from your browser. Offline, no upload, one Python file, no dependencies. Supports Japanese and English exports. [日本語はこちら](#日本語)

## Export a chat from LINE

According to [LINE's help page](https://help.line.me/line/ios/?contentId=20007388):

- **On a phone:** tap the menu at the top of a chat > **Settings** > **Export chat history**, then choose how to save or send the file.
- **On Windows or Mac:** open the chat, click the menu at the top of the screen, then click **Save chat**. LINE saves only the messages currently shown in that chat.

A text file cannot be used to restore a chat in LINE.

## Usage

1. Save the export as a .txt file and open a terminal in the folder containing this script:

```bash
python3 line_to_html.py line-chat.txt > chat.html
```

2. Open `chat.html` in a browser and use *Print > Save as PDF*.

The script reads UTF-8 files, with or without a BOM. It shows the date, time and sender of each message, keeps multi-line messages, and includes the SHA-256 hash of the input file. Sticker and photo markers such as `[スタンプ]`, `[写真]`, `[Sticker]` and `[Photo]` are kept as text; the original images are not included.

## Privacy

Everything runs offline on your computer. The script does not upload your chat, and the HTML file contains no external images, fonts or scripts. The bottom of the page contains a link to ChatExhibit, which opens only if you click it.

## Need an evidence-ready PDF?

This free script makes a simple transcript. It does not add page numbers or a verification page. For an evidence-ready PDF with page numbers, SHA-256 and verification, **[ChatExhibit for LINE](https://martincrescenzo-dotcom.github.io/chatexhibit/line-chat-history-to-pdf/)** runs in your browser. The preview is free; the Exhibit edition costs **€9 one-time**. Neither tool certifies that a chat is authentic.

## Testing

Tested only on made-up Japanese and English files, not on real LINE exports. LINE may write other formats. If yours fails, open an issue with the error text. Do not post your messages.

```bash
python3 -m unittest discover -s tests -v
```

See also: [whatsapp-chat-to-pdf](https://github.com/martincrescenzo-dotcom/whatsapp-chat-to-pdf), [telegram-chat-to-pdf](https://github.com/martincrescenzo-dotcom/telegram-chat-to-pdf), [discord-chat-to-pdf](https://github.com/martincrescenzo-dotcom/discord-chat-to-pdf), [instagram-chat-to-pdf](https://github.com/martincrescenzo-dotcom/instagram-chat-to-pdf), [slack-export-to-pdf](https://github.com/martincrescenzo-dotcom/slack-export-to-pdf), [sms-backup-to-pdf](https://github.com/martincrescenzo-dotcom/sms-backup-to-pdf).

Not affiliated with LINE or LY Corporation. I maintain both this script and ChatExhibit.

## 日本語

LINEから書き出したトーク履歴のテキストファイル（.txt）を、印刷しやすいHTMLに変換する無料のツールです。作成したHTMLをブラウザで開き、印刷メニューからPDFとして保存できます。Python 3だけで動作し、追加のインストールは不要です。日本語と英語の形式に対応しています。

**トーク履歴の書き出し方**（[LINEヘルプセンター](https://help.line.me/line/ios/?contentId=20007388&lang=ja)より）

- スマートフォン：トーク画面上部のメニューから［設定］>［トーク履歴を送信］をタップし、送信方法を選びます。
- Windows・Mac：保存したいトークを開き、画面上部のメニューから［トークを保存］をクリックします。現在表示されているトーク履歴のみ保存されます。

**使い方**

```bash
python3 line_to_html.py line-chat.txt > chat.html
```

変換はすべてお使いのパソコン上で行われ、トークの内容が外部に送信されることはありません。入力ファイルのSHA-256ハッシュも表示されます。スタンプや写真は、`[スタンプ]`や`[写真]`という文字で表示されます。

ページ番号、SHA-256、確認機能のある証拠提出用のPDFが必要な場合は、ブラウザ上で動く[ChatExhibit](https://martincrescenzo-dotcom.github.io/chatexhibit/line-chat-history-to-pdf/)をご利用ください。プレビューは無料で、Exhibit版は一度だけ9ユーロのお支払いが必要です。

動作確認は架空のデータでのみ行っており、実際にLINEから書き出したファイルでは確認していません。本ツールはLINEおよびLINEヤフー株式会社とは関係ありません。

## License

MIT
