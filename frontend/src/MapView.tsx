import { useRef, useEffect, useState } from "react";
import L from "leaflet";
import type { Geometry } from "geojson";
import type { MapArea, Answer } from "./api";
export function MapView({
  site,
  answer,
  pick,
}: {
  site?: MapArea;
  answer?: Answer;
  pick: (s: string) => void;
}) {
  const map = useRef<L.Map | null>(null);
  const draw = useRef<L.FeatureGroup | null>(null);
  const choose = useRef(pick);
  choose.current = pick;
  const [center, setCenter] = useState("");
  const [detail, setDetail] = useState(false);
  useEffect(() => {
    const leafletMap = L.map("map", {
      worldCopyJump: true,
      zoomAnimation: false,
      fadeAnimation: false,
      attributionControl: false,
      minZoom: 1,
    }).setView([29, 12], 2);
    map.current = leafletMap;
    const grid = L.layerGroup().addTo(leafletMap);
    let coast: L.GeoJSON | undefined;
    const redraw = () => {
      const centerPoint = leafletMap.getCenter().wrap();
      setCenter(centerPoint.lat.toFixed(4) + ", " + centerPoint.lng.toFixed(4));
      const close = leafletMap.getZoom() > 5;
      setDetail(close);
      if (coast) {
        if (close) coast.remove();
        else coast.addTo(leafletMap);
      }
      grid.clearLayers();
      const bounds = leafletMap.getBounds(),
        step =
          10 **
          Math.floor(Math.log10((bounds.getEast() - bounds.getWest()) / 3));
      const line = (points: L.LatLngExpression[]) =>
        L.polyline(points, {
          color: "#739998",
          weight: 1,
          opacity: 0.25,
          interactive: false,
        }).addTo(grid);
      for (
        let x = Math.ceil(bounds.getWest() / step) * step;
        x < bounds.getEast();
        x += step
      )
        line([
          [bounds.getSouth(), x],
          [bounds.getNorth(), x],
        ]);
      for (
        let y = Math.ceil(bounds.getSouth() / step) * step;
        y < bounds.getNorth();
        y += step
      )
        line([
          [y, bounds.getWest()],
          [y, bounds.getEast()],
        ]);
    };
    leafletMap.on("moveend", redraw);
    leafletMap.on("click", (e) => {
      const point = e.latlng.wrap();
      choose.current(point.lat.toFixed(6) + ", " + point.lng.toFixed(6));
    });
    L.control.scale({ imperial: false }).addTo(leafletMap);
    draw.current = L.featureGroup().addTo(leafletMap);
    fetch("/land.geojson")
      .then((r) => r.json())
      .then((data) => {
        coast = L.geoJSON(data, {
          interactive: false,
          style: {
            weight: 1,
            color: "#85a49d",
            fillColor: "#f9faf4",
            fillOpacity: 1,
          },
        });
        redraw();
      });
    redraw();
    const resize = new ResizeObserver(() => {
      leafletMap.invalidateSize();
      if (draw.current?.getBounds().isValid()) fit();
    });
    resize.observe(leafletMap.getContainer());
    return () => {
      resize.disconnect();
      leafletMap.remove();
    };
  }, []);
  function fit() {
    const bounds = draw.current?.getBounds();
    if (bounds?.isValid())
      map.current?.fitBounds(bounds, {
        paddingTopLeft: [48, 40],
        paddingBottomRight: [48, 88],
        animate: false,
      });
    else map.current?.setView([29, 12], 2);
  }
  useEffect(() => {
    const layer = draw.current!;
    layer.clearLayers();
    if (!site) return;
    const add = (geo: Geometry, color: string, dashArray?: string) =>
      L.geoJSON(geo, {
        interactive: false,
        style: { color, weight: 2, fillOpacity: 0.13, dashArray },
      }).addTo(layer);
    if (site.ring) add(site.ring, "#52636a", "5 5");
    add(site.geometry, "#17665d");
    site.zones.forEach((zone) => add(zone.geometry, "#946200"));
    for (const side of ["upstream", "downstream"]) {
      const reach = answer?.connected_reaches?.[side];
      if (reach)
        add(
          reach,
          side === "upstream" ? "#385298" : "#007ca4",
          side === "upstream" ? "7 3" : undefined,
        );
    }
    fit();
  }, [site, answer]);
  return (
    <section className="mapbox" aria-label="Study area map">
      <div
        id="map"
        aria-label="Select a point or enter coordinates in the form"
      />
      <button className="fit" onClick={fit}>
        {site ? "Fit area" : "World view"}
      </button>
      <div className="legend">
        {site ? (
          <>
            <i /> Study area {site.ring ? "　┄ 250 m ring" : ""}{" "}
            {site.zones.length > 0 && " · Gold zones"}{" "}
            {answer?.connected_reaches?.upstream &&
              " · Dashed upstream, solid downstream"}
          </>
        ) : (
          "Select a point on the map"
        )}
      </div>
      <div className="coords">
        {center}　·　
        {detail ? "Local grid · No basemap" : "Natural Earth · Leaflet"}
      </div>
    </section>
  );
}
