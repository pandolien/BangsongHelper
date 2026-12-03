"""
시청자 뽑기 창 (달리기 경주)
============================
모집 시작 → 채팅에 키워드 → 모집 마감 → 경주 시작. 경주 화면은 OBS 브라우저 소스 /race 에 나와요.
"""

from typing import Callable

# [중요] socketio 는 반드시 PySide6 보다 "먼저" 불러와야 해요.
import socketio  # noqa: F401  (순서 맞추기용)
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton, QVBoxLayout,
)

from race_draw import Participants, SimulateRace

LIST_EVENT_CHOICES = [("중간 이벤트: 확률대로", None), ("시험용: 회오리 강제", "tornado"), ("시험용: 충격파 강제", "shock")]


class RaceWindow(QDialog):
    def __init__(self, objHub, objOverlay, fnEnsureOverlay: Callable[[], None], fnLog: Callable[[str], None], objParent=None):
        super().__init__(objParent)
        self.setWindowTitle("시청자 뽑기 (달리기 경주)")
        self.resize(440, 560)
        self.objHub, self.objOverlay = objHub, objOverlay
        self.fnEnsureOverlay, self.fnLog = fnEnsureOverlay, fnLog
        self.objPeople = Participants()
        self.setWinners = set()
        self.bRecruiting = False

        objLayout = QVBoxLayout(self)
        objRow = QHBoxLayout()
        objRow.addWidget(QLabel("참여 키워드"))
        self.editKeyword = QLineEdit("!참여")
        objRow.addWidget(self.editKeyword, 1)
        self.btnRecruit = QPushButton("모집 시작")
        self.btnRecruit.clicked.connect(self.OnRecruitClicked)
        objRow.addWidget(self.btnRecruit)
        objLayout.addLayout(objRow)
        self.chkStaff = QCheckBox("스트리머 · 매니저 제외")
        self.chkStaff.setChecked(True)
        self.chkWinners = QCheckBox("이미 당첨된 사람 제외")
        self.chkWinners.setChecked(True)
        objLayout.addWidget(self.chkStaff)
        objLayout.addWidget(self.chkWinners)
        self.lblCount = QLabel("참여자 0명")
        objLayout.addWidget(self.lblCount)
        self.listPeople = QListWidget()
        objLayout.addWidget(self.listPeople, 1)
        self.cmbEvent = QComboBox()
        for strText, objValue in LIST_EVENT_CHOICES:
            self.cmbEvent.addItem(strText, objValue)
        objLayout.addWidget(self.cmbEvent)
        objRow2 = QHBoxLayout()
        for strText, fnClicked in (("시험 참여자 넣기", self.OnAddTestClicked), ("명단 비우기", self.OnClearClicked)):
            btn = QPushButton(strText)
            btn.clicked.connect(fnClicked)
            objRow2.addWidget(btn)
        objLayout.addLayout(objRow2)
        self.btnStart = QPushButton("경주 시작")
        self.btnStart.clicked.connect(self.OnStartClicked)
        objLayout.addWidget(self.btnStart)
        objRow3 = QHBoxLayout()
        for strText, fnClicked in (("OBS 주소 복사", self.OnCopyClicked), ("브라우저로 보기", self.OnBrowserClicked),
                                   ("화면 지우기", lambda: self.objOverlay.SetRace(None))):
            btn = QPushButton(strText)
            btn.clicked.connect(fnClicked)
            objRow3.addWidget(btn)
        objLayout.addLayout(objRow3)
        self.lblResult = QLabel("")
        self.lblResult.setWordWrap(True)
        objLayout.addWidget(self.lblResult)
        self.objHub.sigChat.connect(self._OnChat)

    def OnRecruitClicked(self) -> None:
        self.bRecruiting = not self.bRecruiting
        self.btnRecruit.setText("모집 마감" if self.bRecruiting else "모집 시작")
        self.editKeyword.setEnabled(not self.bRecruiting)
        if self.bRecruiting:
            self.objHub.Join(self)
        else:
            self.objHub.Leave(self)

    def _OnChat(self, objMessage) -> None:
        if not self.bRecruiting:
            return
        if self.objPeople.Offer(self.editKeyword.text().strip(), objMessage.strContent, objMessage.strSenderChannelId,
                                objMessage.strNickname, objMessage.strUserRole, self.chkStaff.isChecked(),
                                self.setWinners if self.chkWinners.isChecked() else ()):
            self._Added(objMessage.strNickname)

    def _Added(self, strName: str) -> None:
        self.listPeople.addItem(strName)
        self.lblCount.setText(f"참여자 {len(self.objPeople.dictNames)}명")

    def OnAddTestClicked(self) -> None:
        for strName in ("철수", "영희", "민수", "지우", "하늘", "도윤", "서연", "준호"):
            strId = "test:" + strName
            if strId not in self.objPeople.dictNames:
                self.objPeople.dictNames[strId] = strName
                self._Added(strName)

    def OnClearClicked(self) -> None:
        self.objPeople = Participants()
        self.listPeople.clear()
        self.lblCount.setText("참여자 0명")

    def _EnsureUrl(self) -> str:
        self.fnEnsureOverlay()
        strUrl = self.objOverlay.RaceUrl()
        if not strUrl:
            self.lblResult.setText("OBS 화면을 켜지 못했어요. [보기] → 로그를 확인해 주세요.")
        return strUrl

    def OnCopyClicked(self) -> None:
        strUrl = self._EnsureUrl()
        if strUrl:
            QGuiApplication.clipboard().setText(strUrl)
            self.lblResult.setText(f"복사했어요: {strUrl}")

    def OnBrowserClicked(self) -> None:
        strUrl = self._EnsureUrl()
        if strUrl:
            QDesktopServices.openUrl(QUrl(strUrl))

    def OnStartClicked(self) -> None:
        dictNames = {strId: strName for strId, strName in self.objPeople.dictNames.items()
                     if not (self.chkWinners.isChecked() and strId in self.setWinners)}
        if len(dictNames) < 2:
            self.lblResult.setText("참여자가 2명 이상이어야 해요.")
            return
        if not self._EnsureUrl():
            return
        if self.bRecruiting:
            self.OnRecruitClicked()
        dictRace = SimulateRace(dictNames, strForceEvent=self.cmbEvent.currentData())
        strWinnerId = dictRace.pop("winnerId")
        self.objOverlay.SetRace(dictRace)
        self.btnStart.setEnabled(False)
        self.lblResult.setText("경주 중이에요…")
        QTimer.singleShot(int((dictRace["winTime"] + 5) * 1000), lambda: self._Finish(strWinnerId, dictNames[strWinnerId]))

    def _Finish(self, strWinnerId: str, strName: str) -> None:
        if not strWinnerId.startswith("test:"):
            self.setWinners.add(strWinnerId)
        self.btnStart.setEnabled(True)
        self.btnStart.setText("다시 뽑기")
        self.lblResult.setText(f"우승: {strName} 님")
        self.fnLog(f"[뽑기] 우승: {strName}")

    def hideEvent(self, objEvent) -> None:  # noqa: N802 (Qt 가 정한 이름)
        if self.bRecruiting:
            self.OnRecruitClicked()
        super().hideEvent(objEvent)
