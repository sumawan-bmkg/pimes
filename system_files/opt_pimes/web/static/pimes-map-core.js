/**
 * PIMES V9.5-R Unified Map Core Engine
 * Authoritative 24-Station Canonical Network Registry & Dynamic Data Availability
 * Shared Map Engine: Production Smart Map Reference (OSM WGS-84, Zero External API Keys)
 */

const PIMESMapCore = {
  // Canonical OpenStreetMap Tile Configuration (Zero API Key Dependency)
  TILE_PROVIDER: 'OpenStreetMap',
  TILE_URL: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
  ATTRIBUTION: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a> contributors',
  MAX_ZOOM: 19,
  DEFAULT_CENTER: [-2.5, 118.0],
  DEFAULT_ZOOM: 5,

  // Authoritative 24-Station Canonical Network Registry
  CANONICAL_24_STATIONS: [
    { code: 'ALR', name: 'Alor, NTT', lat: -8.14423, lon: 124.59000, region: 'BALI_NUSRA', status: 'DATA_READY', ready: true },
    { code: 'LUT', name: 'Lombok Utara, NTB', lat: -8.21959, lon: 116.40700, region: 'BALI_NUSRA', status: 'DATA_READY', ready: true },
    { code: 'LWK', name: 'Luwuk, Sulawesi Tengah', lat: -1.00019, lon: 122.78400, region: 'SULAWESI', status: 'DATA_READY', ready: true },
    { code: 'PLU', name: 'Palu, Sulawesi Tengah', lat: -0.62027, lon: 119.85900, region: 'SULAWESI', status: 'DATA_READY', ready: true },
    { code: 'AMB', name: 'Ambon, Maluku', lat: -3.67585, lon: 128.11100, region: 'MALUKU', status: 'DATA_READY', ready: true },
    { code: 'TRT', name: 'Tretes, Jawa Timur', lat: -7.70543, lon: 112.63500, region: 'JAWA', status: 'DATA_READY', ready: true },
    { code: 'GTO', name: 'Gorontalo, Gorontalo', lat: 0.55597, lon: 123.14100, region: 'SULAWESI', status: 'DATA_READY', ready: true },
    { code: 'SMI', name: 'Saumlaki, Maluku Tenggara', lat: -7.66885, lon: 131.57900, region: 'MALUKU', status: 'DATA_NOT_AVAILABLE', ready: false },
    { code: 'TND', name: 'Tondano, Sulawesi Utara', lat: 1.29462, lon: 124.92500, region: 'SULAWESI', status: 'DATA_NOT_AVAILABLE', ready: false },
    { code: 'YOG', name: 'Yogyakarta, DIY', lat: -7.73119, lon: 110.35400, region: 'JAWA', status: 'DATA_READY', ready: true },
    { code: 'TNT', name: 'Ternate, Maluku Utara', lat: 0.81257, lon: 127.36700, region: 'MALUKU', status: 'DATA_READY', ready: true },
    { code: 'TRD', name: 'Tarakan, Kaltara', lat: 2.13628, lon: 117.42400, region: 'KALIMANTAN', status: 'DATA_NOT_AVAILABLE', ready: false },
    { code: 'CLP', name: 'Cilacap, Jawa Tengah', lat: -7.71940, lon: 109.01500, region: 'JAWA', status: 'DATA_READY', ready: true },
    { code: 'SRO', name: 'Sorong, Papua Barat Daya', lat: -0.86283, lon: 131.25900, region: 'PAPUA', status: 'DATA_NOT_AVAILABLE', ready: false },
    { code: 'SKB', name: 'Sukabumi, Jawa Barat', lat: -7.07442, lon: 106.53100, region: 'JAWA', status: 'DATA_READY', ready: true },
    { code: 'SRG', name: 'Serang, Banten', lat: -6.17132, lon: 106.05100, region: 'JAWA', status: 'CONTROL_ONLY', ready: false, control: true },
    { code: 'LPS', name: 'Kalianda, Lampung Selatan', lat: -5.78870, lon: 105.58300, region: 'SUMATERA', status: 'DATA_READY', ready: true },
    { code: 'LWA', name: 'Liwa, Lampung', lat: -5.01744, lon: 104.05800, region: 'SUMATERA', status: 'DATA_NOT_AVAILABLE', ready: false },
    { code: 'KPY', name: 'Kepahiang, Bengkulu', lat: -3.67999, lon: 102.58200, region: 'SUMATERA', status: 'CONTROL_ONLY', ready: false, control: true },
    { code: 'JYP', name: 'Jayapura, Papua', lat: -2.51447, lon: 140.70400, region: 'PAPUA', status: 'DATA_NOT_AVAILABLE', ready: false },
    { code: 'SCN', name: 'Sicincin, Sumatera Barat', lat: -0.54588, lon: 100.29800, region: 'SUMATERA', status: 'DATA_NOT_AVAILABLE', ready: false },
    { code: 'GSI', name: 'Gunungsitoli, Nias', lat: 1.30396, lon: 97.57550, region: 'SUMATERA', status: 'DATA_NOT_AVAILABLE', ready: false },
    { code: 'MLB', name: 'Meulaboh, Aceh', lat: 4.04902, lon: 96.24770, region: 'SUMATERA', status: 'DATA_READY', ready: true },
    { code: 'SBG', name: 'Sabang, Aceh', lat: 5.87679, lon: 95.33820, region: 'SUMATERA', status: 'DATA_NOT_AVAILABLE', ready: false }
  ],

  // 13 Active Continuous Observational Stations (Current Data-Ready Subset)
  ACTIVE_13_STATIONS: [
    { code: 'ALR', name: 'Alor, NTT', lat: -8.14423, lon: 124.59000, region: 'BALI_NUSRA' },
    { code: 'AMB', name: 'Ambon, Maluku', lat: -3.67585, lon: 128.11100, region: 'MALUKU' },
    { code: 'CLP', name: 'Cilacap, Jawa Tengah', lat: -7.71940, lon: 109.01500, region: 'JAWA' },
    { code: 'GTO', name: 'Gorontalo, Gorontalo', lat: 0.55597, lon: 123.14100, region: 'SULAWESI' },
    { code: 'LPS', name: 'Lampung Selatan, Lampung', lat: -5.78870, lon: 105.58300, region: 'SUMATERA' },
    { code: 'LUT', name: 'Lombok Utara, NTB', lat: -8.21959, lon: 116.40700, region: 'BALI_NUSRA' },
    { code: 'LWK', name: 'Luwuk, Sulawesi Tengah', lat: -1.00019, lon: 122.78400, region: 'SULAWESI' },
    { code: 'MLB', name: 'Meulaboh, Aceh', lat: 4.04902, lon: 96.24770, region: 'SUMATERA' },
    { code: 'PLU', name: 'Palu, Sulawesi Tengah', lat: -0.62027, lon: 119.85900, region: 'SULAWESI' },
    { code: 'SKB', name: 'Sukabumi, Jawa Barat', lat: -7.07442, lon: 106.53100, region: 'JAWA' },
    { code: 'TNT', name: 'Ternate, Maluku Utara', lat: 0.81257, lon: 127.36700, region: 'MALUKU' },
    { code: 'TRT', name: 'Tretes, Jawa Timur', lat: -7.70543, lon: 112.63500, region: 'JAWA' },
    { code: 'YOG', name: 'Yogyakarta, DIY', lat: -7.73119, lon: 110.35400, region: 'JAWA' }
  ],

  // Non-Active Forensic Control Stations
  FORENSIC_CONTROLS: [
    { code: 'SRG', name: 'Serang, Banten (Forensic Control)', lat: -6.17132, lon: 106.05100, region: 'JAWA' },
    { code: 'KPY', name: 'Kepahiang, Bengkulu (Forensic Control)', lat: -3.67999, lon: 102.58200, region: 'SUMATERA' }
  ],

  /**
   * Initializes a standard Leaflet map using Smart Map canonical tile provider
   */
  createMap(containerId, options = {}) {
    if (typeof L === 'undefined') {
      console.error('[PIMESMapCore] Leaflet library not loaded.');
      const el = document.getElementById(containerId);
      if (el) el.innerHTML = '<div style="padding:2rem;color:#ef4444;text-align:center;">Leaflet Map Library Unavailable</div>';
      return null;
    }

    const center = options.center || this.DEFAULT_CENTER;
    const zoom = options.zoom || this.DEFAULT_ZOOM;

    const map = L.map(containerId, {
      zoomControl: options.zoomControl !== false,
      attributionControl: true,
      minZoom: 3,
      maxZoom: 18,
      ...options
    }).setView(center, zoom);

    // Standard OpenStreetMap Tile Layer
    const tileLayer = L.tileLayer(this.TILE_URL, {
      maxZoom: this.MAX_ZOOM,
      attribution: this.ATTRIBUTION
    });

    // Offline / Tile Error Handling
    tileLayer.on('tileerror', function(err) {
      console.warn('[PIMESMapCore] Tile load notice: Using vector rendering.');
    });

    tileLayer.addTo(map);

    // Add scale bar
    L.control.scale({ imperial: false, metric: true, position: 'bottomleft' }).addTo(map);

    return map;
  },

  /**
   * Helper alias for createMap
   */
  createBaseMap(containerId, options = {}) {
    return this.createMap(containerId, options);
  },

  /**
   * Render all 24 canonical network stations on the map
   */
  renderCanonicalNetworkStations(mapInstance) {
    if (!mapInstance) return null;
    const stationLayer = L.layerGroup().addTo(mapInstance);

    this.CANONICAL_24_STATIONS.forEach(s => {
      let iconHtml = '';
      let markerClass = '';
      
      if (s.ready) {
        markerClass = 'marker-stn-ready';
        iconHtml = `<div style="background:#2563eb; color:#fff; font-weight:bold; font-size:10px; border-radius:4px; padding:2px 4px; border:1px solid #fff; box-shadow:0 0 6px rgba(37,99,235,0.6);">${s.code}</div>`;
      } else if (s.control) {
        markerClass = 'marker-stn-control';
        iconHtml = `<div style="background:#d97706; color:#fff; font-weight:bold; font-size:10px; border-radius:4px; padding:2px 4px; border:1px solid #fed7aa; box-shadow:0 0 6px rgba(217,119,6,0.6);">${s.code}*</div>`;
      } else {
        markerClass = 'marker-stn-unavail';
        iconHtml = `<div style="background:#475569; color:#94a3b8; font-size:9px; border-radius:3px; padding:1px 3px; border:1px dashed #64748b; opacity:0.8;">${s.code}</div>`;
      }

      const customIcon = L.divIcon({
        className: `pimes-station-marker ${markerClass}`,
        html: iconHtml,
        iconSize: [36, 18],
        iconAnchor: [18, 9]
      });

      const statusBadge = s.ready ? 
        '<span style="color:#10b981; font-weight:bold;">🟢 DATA READY</span>' : 
        (s.control ? '<span style="color:#f59e0b; font-weight:bold;">🟡 CONTROL ONLY</span>' : '<span style="color:#94a3b8;">⚪ DATA NOT AVAILABLE</span>');

      const marker = L.marker([s.lat, s.lon], { icon: customIcon });
      marker.bindPopup(`
        <div style="font-size:12px; font-family:sans-serif; color:#fff; background:#1e293b; padding:8px; border-radius:6px;">
          <strong style="color:#38bdf8; font-size:13px;">${s.code} — ${s.name}</strong><br/>
          <strong>Network Status:</strong> 24 Canonical Registered<br/>
          <strong>Data Availability:</strong> ${statusBadge}<br/>
          <strong>Coordinates:</strong> ${s.lat.toFixed(5)}°, ${s.lon.toFixed(5)}°<br/>
          <strong>Region:</strong> ${s.region}
        </div>
      `);
      marker.addTo(stationLayer);
    });

    return stationLayer;
  },

  /**
   * Renders canonical Warning Center forensic overlays from GeoJSON
   */
  renderWarningForensicOverlays(mapInstance, geoData) {
    if (!mapInstance || !geoData || !geoData.features) return {};

    const layers = {
      stations: L.layerGroup().addTo(mapInstance),
      events: L.layerGroup().addTo(mapInstance),
      vectors: L.layerGroup().addTo(mapInstance),
      rings: L.layerGroup().addTo(mapInstance)
    };

    geoData.features.forEach(feature => {
      const props = feature.properties || {};
      const geom = feature.geometry || {};
      const coords = geom.coordinates;

      if (props.feature_type === 'station') {
        const isReady = props.is_data_ready;
        const isControl = props.icon_type === 'station_control_only';
        
        let iconHtml = '';
        if (isReady) {
          iconHtml = `<div style="background:#2563eb; color:#fff; font-weight:bold; font-size:10px; border-radius:4px; padding:2px 4px; border:1px solid #fff; box-shadow:0 0 6px rgba(37,99,235,0.6);">${props.station_code}</div>`;
        } else if (isControl) {
          iconHtml = `<div style="background:#d97706; color:#fff; font-weight:bold; font-size:10px; border-radius:4px; padding:2px 4px; border:1px solid #fed7aa; box-shadow:0 0 6px rgba(217,119,6,0.6);">${props.station_code}*</div>`;
        } else {
          iconHtml = `<div style="background:#334155; color:#94a3b8; font-size:9px; border-radius:3px; padding:1px 3px; border:1px dashed #64748b; opacity:0.8;">${props.station_code}</div>`;
        }

        const customIcon = L.divIcon({
          className: 'pimes-stn-marker',
          html: iconHtml,
          iconSize: [36, 18],
          iconAnchor: [18, 9]
        });

        const marker = L.marker([coords[1], coords[0]], { icon: customIcon });
        marker.bindPopup(`
          <div style="font-size:12px; color:#fff; background:#1e293b; padding:8px; border-radius:6px;">
            <strong style="color:#38bdf8;">${props.station_code} — ${props.station_name}</strong><br/>
            <strong>Status:</strong> ${props.status_label}<br/>
            <strong>Region:</strong> ${props.region}<br/>
            <strong>Lat/Lon:</strong> ${props.latitude.toFixed(4)}°, ${props.longitude.toFixed(4)}°
          </div>
        `);
        marker.addTo(layers.stations);
      } else if (props.feature_type === 'earthquake_event') {
        const marker = L.circleMarker([coords[1], coords[0]], {
          radius: props.marker_size || 8,
          fillColor: props.marker_color || '#3b82f6',
          color: '#ffffff',
          weight: 1.5,
          opacity: 1,
          fillOpacity: 0.85
        });

        marker.bindPopup(`
          <div style="font-size:12px; color:#fff; background:#1e293b; padding:8px; border-radius:6px;">
            <strong style="color:#f59e0b;">Target: ${props.target_id}</strong><br/>
            <strong>Event ID:</strong> ${props.event_id}<br/>
            <strong>Date:</strong> ${props.event_date}<br/>
            <strong>Magnitude:</strong> M ${props.magnitude_observed ? props.magnitude_observed.toFixed(1) : '-'}<br/>
            <strong>Decision:</strong> ${props.decision_badge}<br/>
            <strong>P_peak / P_fused:</strong> ${props.p_peak ? props.p_peak.toFixed(4) : '-'} / ${props.p_fused ? props.p_fused.toFixed(4) : '-'}<br/>
            <strong>Network:</strong> Canonical 24 | Ready 13 | Contrib: ${props.contributors_count || 0}<br/>
            <strong>Nearest Station:</strong> ${props.nearest_station} (${props.dmin_km ? props.dmin_km.toFixed(1) : '-'} km)<br/>
            <a href="${props.case_analysis_url || '#'}" style="color:#38bdf8; text-decoration:underline; font-weight:bold; display:inline-block; margin-top:4px;">Open Case Analysis ➔</a>
          </div>
        `);
        marker.addTo(layers.events);
      } else if (props.feature_type === 'station_event_vector') {
        const line = L.geoJSON(feature, {
          style: {
            color: props.color || '#38bdf8',
            weight: 1.5,
            dashArray: '3, 4',
            opacity: 0.7
          }
        });
        line.addTo(layers.vectors);
      }
    });

    return layers;
  }
};

if (typeof window !== 'undefined') {
  window.PIMESMapCore = PIMESMapCore;
}
