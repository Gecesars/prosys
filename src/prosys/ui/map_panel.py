from __future__ import annotations

import json
import os

from PyQt6.QtCore import QObject, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget

from prosys.domain.execution import SimulationSummary
from prosys.domain.project import Project
from prosys.domain.study import StudyDefinition, StudyMode

try:
    from PyQt6.QtWebChannel import QWebChannel
    from PyQt6.QtWebEngineCore import QWebEngineSettings
    from PyQt6.QtWebEngineWidgets import QWebEngineView
except ImportError:  # pragma: no cover - optional during test environments
    QWebChannel = None
    QWebEngineSettings = None
    QWebEngineView = None


class _MapBridge(QObject):
    coordinate_picked = pyqtSignal(str, float, float)

    @pyqtSlot(str, float, float)
    def notifyCoordinatePicked(self, role: str, latitude: float, longitude: float) -> None:
        self.coordinate_picked.emit(role, latitude, longitude)


class MapPanel(QWidget):
    coordinate_picked = pyqtSignal(str, float, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.current_project: Project | None = None
        self.current_study: StudyDefinition | None = None
        self.current_summary: SimulationSummary | None = None
        self.current_editor_context: dict[str, object] | None = None
        self._pick_target: str | None = None
        self._pick_message = "Clique em 'Capturar no mapa' no painel de dados."
        self._web_ready = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        use_plain_map = os.environ.get("PROSYS_PLAIN_MAP", "").strip() == "1"
        if QWebEngineView is None or QWebChannel is None or use_plain_map:
            self._fallback = QPlainTextEdit()
            self._fallback.setReadOnly(True)
            self._web_view = None
            self._bridge = None
            layout.addWidget(self._fallback)
            self._render_fallback()
            return

        self._web_view = QWebEngineView()
        self._fallback = None
        layout.addWidget(self._web_view)

        settings = self._web_view.settings()
        if QWebEngineSettings is not None:
            settings.setAttribute(
                QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,
                True,
            )

        self._bridge = _MapBridge(self)
        self._bridge.coordinate_picked.connect(self._handle_web_coordinate_pick)
        self._channel = QWebChannel(self._web_view.page())
        self._channel.registerObject("mapBridge", self._bridge)
        self._web_view.page().setWebChannel(self._channel)
        self._web_view.loadFinished.connect(self._on_web_map_loaded)
        self._web_view.setHtml(self._build_map_shell_html(), QUrl("https://prosys.local/"))

    def set_project(self, project: Project | None) -> None:
        self.current_project = project
        self._refresh()

    def set_study(self, study: StudyDefinition | None) -> None:
        self.current_study = study
        self._refresh()

    def set_editor_context(self, context: dict[str, object] | None) -> None:
        self.current_editor_context = context
        self._refresh()

    def set_simulation_summary(self, summary: SimulationSummary | None) -> None:
        self.current_summary = summary
        self._refresh()

    def request_coordinate_pick(self, role: str) -> None:
        role_name = "transmissor" if role == "tx" else "receptor"
        self._pick_target = role
        self._pick_message = f"Clique no mapa para definir as coordenadas do {role_name}."
        self._refresh()

    def _handle_web_coordinate_pick(self, role: str, latitude: float, longitude: float) -> None:
        self._pick_target = None
        self._pick_message = (
            f"Coordenadas capturadas para {role.upper()}: "
            f"{latitude:.6f}, {longitude:.6f}"
        )
        self.coordinate_picked.emit(role, latitude, longitude)
        self._refresh()

    def _on_web_map_loaded(self, ok: bool) -> None:
        self._web_ready = ok
        if ok:
            self._apply_state_to_web_map()

    def _refresh(self) -> None:
        if self._web_view is not None:
            self._apply_state_to_web_map()
        elif self._fallback is not None:
            self._render_fallback()

    def _compose_state(self) -> dict[str, object]:
        project_name = (
            self.current_project.name if self.current_project is not None else "Nenhum projeto"
        )
        study_name = "Nenhum estudo"
        transmitter: dict[str, object] | None = None
        receiver: dict[str, object] | None = None

        if self.current_editor_context is not None:
            study_name = str(self.current_editor_context.get("study_name", "Nenhum estudo"))
            transmitter = self._normalize_site_context(
                self.current_editor_context.get("transmitter"),
            )
            receiver = self._normalize_site_context(
                self.current_editor_context.get("receiver"),
            )
        elif self.current_study is not None:
            study_name = self.current_study.name
            transmitter = {
                "name": self.current_study.transmitter.name,
                "latitude": self.current_study.transmitter.latitude_deg,
                "longitude": self.current_study.transmitter.longitude_deg,
            }
            if (
                self.current_study.mode is StudyMode.POINT_TO_POINT
                and self.current_study.receiver is not None
            ):
                receiver = {
                    "name": self.current_study.receiver.name,
                    "latitude": self.current_study.receiver.latitude_deg,
                    "longitude": self.current_study.receiver.longitude_deg,
                }

        distance = "-"
        render_status = "Aguardando simulacao."
        coverage_overlay_data_url: str | None = None
        coverage_bounds: list[float] | None = None
        if self.current_summary is not None and self.current_summary.distance_km is not None:
            distance = f"{self.current_summary.distance_km:.2f} km"
            details = self.current_summary.details
            if "coverage_overlay_data_url" in details:
                coverage_overlay_data_url = str(details["coverage_overlay_data_url"])
                coverage_bounds = [
                    float(details["coverage_bounds_south"]),
                    float(details["coverage_bounds_west"]),
                    float(details["coverage_bounds_north"]),
                    float(details["coverage_bounds_east"]),
                ]
                render_status = (
                    f"Raster {details['coverage_metric_label']} "
                    f"({float(details['coverage_minimum_value']):.2f} a "
                    f"{float(details['coverage_maximum_value']):.2f})"
                )
            elif "profile_plot_path" in details:
                render_status = (
                    f"Perfil geometrico gerado com clearance minimo estimado de "
                    f"{float(details['profile_clearance_m']):.2f} m"
                )

        return {
            "projectName": project_name,
            "studyName": study_name,
            "distance": distance,
            "renderStatus": render_status,
            "transmitter": transmitter,
            "receiver": receiver,
            "pickTarget": self._pick_target,
            "pickMessage": self._pick_message,
            "coverageOverlayDataUrl": coverage_overlay_data_url,
            "coverageBounds": coverage_bounds,
        }

    def _normalize_site_context(self, raw_site: object) -> dict[str, object] | None:
        if not isinstance(raw_site, dict):
            return None
        try:
            latitude = float(raw_site["latitude"])
            longitude = float(raw_site["longitude"])
        except (KeyError, TypeError, ValueError):
            return None
        return {
            "name": str(raw_site.get("name", "Site")),
            "latitude": latitude,
            "longitude": longitude,
        }

    def _apply_state_to_web_map(self) -> None:
        if self._web_view is None or not self._web_ready:
            return
        payload = json.dumps(self._compose_state(), ensure_ascii=True)
        self._web_view.page().runJavaScript(
            f"window.prosysMap && window.prosysMap.applyState({payload});"
        )

    def _render_fallback(self) -> None:
        if self._fallback is None:
            return

        state = self._compose_state()
        transmitter = state.get("transmitter")
        receiver = state.get("receiver")

        tx_line = "TX: -"
        if isinstance(transmitter, dict):
            tx_line = (
                f"TX: {transmitter['name']} "
                f"({transmitter['latitude']:.6f}, {transmitter['longitude']:.6f})"
            )

        rx_line = "RX: -"
        if isinstance(receiver, dict):
            rx_line = (
                f"RX: {receiver['name']} "
                f"({receiver['latitude']:.6f}, {receiver['longitude']:.6f})"
            )

        self._fallback.setPlainText(
            "Mapa interativo indisponivel neste ambiente.\n\n"
            f"Projeto: {state['projectName']}\n"
            f"Estudo: {state['studyName']}\n"
            f"Distancia: {state['distance']}\n"
            f"{tx_line}\n"
            f"{rx_line}\n"
            f"Captura: {state['pickMessage']}"
        )

    def _build_map_shell_html(self) -> str:
        return """
        <!DOCTYPE html>
        <html>
          <head>
            <meta charset="utf-8" />
            <link
              rel="stylesheet"
              href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
            />
            <style>
              html, body, #map {
                height: 100%;
                margin: 0;
                font-family: "Segoe UI", sans-serif;
                background: #f3f5f7;
              }
              #map {
                position: relative;
              }
              .overlay {
                position: absolute;
                top: 14px;
                left: 14px;
                right: 14px;
                display: flex;
                gap: 12px;
                pointer-events: none;
                z-index: 1000;
              }
              .card {
                min-width: 240px;
                max-width: 420px;
                background: rgba(255, 255, 255, 0.96);
                border: 1px solid #cfd7df;
                border-radius: 6px;
                box-shadow: 0 12px 28px rgba(15, 23, 42, 0.14);
                padding: 12px 14px;
              }
              .card h1 {
                margin: 0 0 6px 0;
                font-size: 16px;
                color: #14324a;
              }
              .label {
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: #5b7288;
                margin-bottom: 4px;
              }
              .value {
                font-size: 14px;
                color: #1f2933;
                margin-bottom: 8px;
              }
              .pick-banner {
                position: absolute;
                left: 14px;
                bottom: 14px;
                z-index: 1000;
                background: rgba(20, 50, 74, 0.94);
                color: #ffffff;
                border-radius: 6px;
                padding: 10px 12px;
                box-shadow: 0 10px 24px rgba(15, 23, 42, 0.18);
                max-width: 460px;
              }
              .pick-banner.active {
                background: rgba(180, 83, 9, 0.96);
              }
              .pick-title {
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                opacity: 0.8;
                margin-bottom: 4px;
              }
              .pick-text {
                font-size: 14px;
                line-height: 1.35;
              }
              .map-tag {
                position: absolute;
                right: 14px;
                bottom: 14px;
                z-index: 1000;
                background: rgba(255, 255, 255, 0.95);
                border: 1px solid #cfd7df;
                border-radius: 4px;
                padding: 8px 10px;
                color: #14324a;
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                box-shadow: 0 8px 20px rgba(15, 23, 42, 0.1);
              }
            </style>
          </head>
          <body>
            <div id="map"></div>
            <div class="overlay">
              <div class="card">
                <h1>Workspace cartografico</h1>
                <div class="label">Projeto ativo</div>
                <div class="value" id="projectValue">Nenhum projeto</div>
                <div class="label">Estudo em foco</div>
                <div class="value" id="studyValue">Nenhum estudo</div>
              </div>
              <div class="card">
                <h1>Contexto tecnico</h1>
                <div class="label">Ultima distancia simulada</div>
                <div class="value" id="distanceValue">-</div>
                <div class="label">Produto em foco</div>
                <div class="value" id="renderValue">Aguardando simulacao</div>
                <div class="label">Cursor / ultimo clique</div>
                <div class="value" id="cursorValue">Aguardando interacao no mapa</div>
              </div>
            </div>
            <div id="pickBanner" class="pick-banner">
              <div class="pick-title" id="pickTitle">Captura de coordenadas</div>
              <div class="pick-text" id="pickText">
                Clique em "Capturar no mapa" no painel de dados.
              </div>
            </div>
            <div class="map-tag">Base cartografica: OpenStreetMap</div>
            <script src="qrc:///qtwebchannel/qwebchannel.js"></script>
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <script>
              const defaultCenter = [-23.55052, -46.633308];
              let map = null;
              let txMarker = null;
              let rxMarker = null;
              let pickMarker = null;
              let coverageOverlay = null;
              let profileLine = null;
              let activePickTarget = null;
              let lastViewportSignature = "";

              function updateText(id, value) {
                document.getElementById(id).textContent = value;
              }

              function updatePickBanner(isActive, text) {
                const banner = document.getElementById("pickBanner");
                const title = document.getElementById("pickTitle");
                banner.classList.toggle("active", isActive);
                title.textContent = isActive ? "Captura ativa" : "Captura de coordenadas";
                document.getElementById("pickText").textContent = text;
                if (map) {
                  map.getContainer().style.cursor = isActive ? "crosshair" : "";
                }
              }

              function createOrMoveMarker(marker, latitude, longitude, color, label) {
                if (marker === null) {
                  marker = L.circleMarker([latitude, longitude], {
                    radius: 8,
                    color: color,
                    weight: 3,
                    fillColor: color,
                    fillOpacity: 0.35
                  }).addTo(map);
                } else {
                  marker.setLatLng([latitude, longitude]);
                }
                marker.bindTooltip(label, { direction: "top" });
                return marker;
              }

              function removeMarker(marker) {
                if (marker !== null) {
                  map.removeLayer(marker);
                }
                return null;
              }

              function applyState(state) {
                updateText("projectValue", state.projectName || "Nenhum projeto");
                updateText("studyValue", state.studyName || "Nenhum estudo");
                updateText("distanceValue", state.distance || "-");
                updateText("renderValue", state.renderStatus || "Aguardando simulacao");

                const points = [];
                if (state.transmitter) {
                  txMarker = createOrMoveMarker(
                    txMarker,
                    state.transmitter.latitude,
                    state.transmitter.longitude,
                    "#1d4ed8",
                    "TX: " + (state.transmitter.name || "TX")
                  );
                  points.push([state.transmitter.latitude, state.transmitter.longitude]);
                } else {
                  txMarker = removeMarker(txMarker);
                }

                if (state.receiver) {
                  rxMarker = createOrMoveMarker(
                    rxMarker,
                    state.receiver.latitude,
                    state.receiver.longitude,
                    "#15803d",
                    "RX: " + (state.receiver.name || "RX")
                  );
                  points.push([state.receiver.latitude, state.receiver.longitude]);
                } else {
                  rxMarker = removeMarker(rxMarker);
                }

                if (state.transmitter && state.receiver) {
                  const profilePoints = [
                    [state.transmitter.latitude, state.transmitter.longitude],
                    [state.receiver.latitude, state.receiver.longitude]
                  ];
                  if (profileLine === null) {
                    profileLine = L.polyline(profilePoints, {
                      color: "#0f766e",
                      weight: 3,
                      opacity: 0.9,
                      dashArray: "8 6"
                    }).addTo(map);
                  } else {
                    profileLine.setLatLngs(profilePoints);
                  }
                } else if (profileLine !== null) {
                  map.removeLayer(profileLine);
                  profileLine = null;
                }

                if (state.coverageOverlayDataUrl && state.coverageBounds) {
                  const bounds = [
                    [state.coverageBounds[0], state.coverageBounds[1]],
                    [state.coverageBounds[2], state.coverageBounds[3]]
                  ];
                  if (coverageOverlay === null) {
                    coverageOverlay = L.imageOverlay(
                      state.coverageOverlayDataUrl,
                      bounds,
                      { opacity: 0.72, interactive: false }
                    ).addTo(map);
                  } else {
                    coverageOverlay.setUrl(state.coverageOverlayDataUrl);
                    coverageOverlay.setBounds(bounds);
                  }
                } else if (coverageOverlay !== null) {
                  map.removeLayer(coverageOverlay);
                  coverageOverlay = null;
                }

                const viewportSignature = JSON.stringify(points);
                if (viewportSignature !== lastViewportSignature) {
                  lastViewportSignature = viewportSignature;
                  if (points.length === 1) {
                    map.setView(points[0], 12);
                  } else if (points.length > 1) {
                    map.fitBounds(points, { padding: [60, 60] });
                  } else {
                    map.setView(defaultCenter, 11);
                  }
                }

                activePickTarget = state.pickTarget || null;
                updatePickBanner(Boolean(activePickTarget), state.pickMessage || "");
              }

              function initMapBridge() {
                if (typeof qt === "undefined" || typeof QWebChannel === "undefined") {
                  return;
                }

                new QWebChannel(qt.webChannelTransport, function(channel) {
                  window.mapBridge = channel.objects.mapBridge;
                });
              }

              function initMap() {
                map = L.map("map", {
                  zoomControl: true,
                  preferCanvas: true
                }).setView(defaultCenter, 11);
                L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
                  maxZoom: 19,
                  attribution: "&copy; OpenStreetMap contributors"
                }).addTo(map);

                map.on("mousemove", function(event) {
                  updateText(
                    "cursorValue",
                    event.latlng.lat.toFixed(6) + ", " + event.latlng.lng.toFixed(6)
                  );
                });

                map.on("click", function(event) {
                  const latitude = Number(event.latlng.lat.toFixed(6));
                  const longitude = Number(event.latlng.lng.toFixed(6));
                  updateText("cursorValue", latitude.toFixed(6) + ", " + longitude.toFixed(6));

                  pickMarker = createOrMoveMarker(
                    pickMarker,
                    latitude,
                    longitude,
                    "#b45309",
                    "Ponto selecionado"
                  );

                  if (activePickTarget && window.mapBridge) {
                    window.mapBridge.notifyCoordinatePicked(activePickTarget, latitude, longitude);
                  }
                });
              }

              window.prosysMap = { applyState };

              initMap();
              initMapBridge();
              updatePickBanner(false, "Clique em 'Capturar no mapa' no painel de dados.");
            </script>
          </body>
        </html>
        """
