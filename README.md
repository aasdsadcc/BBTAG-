虽然单独打补丁后也可以和原版游戏进行联机，但是为了防止出现数据不同步的情况，请还是双方都打补丁后进行游戏，谢谢
# BBTAG-
优化卡同步，优化卡上传，优化对战掉线，优化数据不同步
修复几乎所有的steam联机问题
以下是说明修复的内容
1.去除arc网络连接，屏蔽arc已纯P2P方式联机（会导致线上大厅无法使用，但房间对战和匹配对战不影响）
2.bbtag,exe改为脱离卡同步面板，支持调输入延迟0-4档，F8可以在卡同步卡黑屏的时候强制断开steamp2p房间连接实现脱离卡死状态，F9为隐藏面板（房主无法使用F8脱离功能，这是为了防止幽灵房间出现）
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/3973a534-beca-4be6-a227-5e8365a74e20" />
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/8e409346-d419-46c7-a042-179918b064be" />
3.修改GGPO代码，源代码中如果10000ms收不到对方的包的话则会直接判定掉线，从而引发数据不同步游戏卡死，修改为永不触发掉线
4.修复游戏开局前AB反选，网络波动时候无法准确识别上场人物导致数据不同步异次元的问题，现在可以完全正常的AB或者BA排序选人上场
5.优化同步逻辑，对战的双方只需要同步完成即可进入游戏，无需等待观战的用户是否准备就绪，同理，观战的人也不会等其他观战的同步数据，从而达到快速同步的效果
6.脱离卡同步面板增加UDP提前通信心跳的功能，为50MS的互相心跳维持P2P通道，从而达到快速预热，P2P同步将会更快更稳定
7.<img width="802" height="512" alt="image" src="https://github.com/user-attachments/assets/013c61b2-ba8d-42d9-a1d7-63fe4bc075da" />
启动器的面板左边中国服务器的中继服务器P2P连接，右边则为正常的steam国际中继服务器P2P连接，通常除中国外的玩家请用右边的游玩即可
以上即是所有修复的内容，最后想说的是补丁可能会报毒，但中国的火绒杀毒软件是没检测到问题的，谢谢

While it is possible to connect with the vanilla game after applying the patch on only one side, **to avoid data desync, both players should install the patch before playing**. Thank you
# BBTAG-

Optimized sync freeze, upload freeze, battle disconnections, and data desync issues
Fixed nearly all Steam online multiplayer problems

Below is a breakdown of the fixes:

1. Removed ARC networking connections and blocked ARC, using pure P2P for online play. This disables the public lobby, but private rooms and matchmaking still work.
2. BBTAG.exe is decoupled from the sync panel. Input latency can now be adjusted across 0–4 levels. Press F8 to force-disconnect the Steam P2P room and escape a freeze caused by sync hang or black screen. F9 toggles panel visibility. Hosts cannot use F8 disconnect to prevent ghost rooms.
3. Modified GGPO code. The original source would trigger a disconnect and cause desync / game freeze if no packets were received for 10000ms. This threshold is changed so this disconnect trigger never fires.
4. Fixed character selection desync / "alternate dimension" bugs during pre-match AB/BA side swap. Network fluctuation previously caused incorrect character recognition. AB or BA order selection now works reliably.
5. Reworked synchronization logic. Only the two competing players need to finish sync to start the match; spectators no longer block match start. Spectators also do not wait for other spectators to finish syncing, greatly speeding up sync.
6. The standalone sync panel adds an early UDP heartbeat system. Peers exchange keep-alive packets every 50ms to warm up the P2P tunnel, making P2P sync faster and more stable.
7. The launcher panel has a China relay P2P server on the left, and the standard international Steam relay P2P server on the right. Players outside mainland China should use the right-hand option.

These are all included fixes.
Note: This patch may trigger false antivirus alerts. No threats were detected by Huorong Security.




