"""SVG visualization for mix plans.

This module generates SVG visualizations showing track timelines, transitions,
and overlaps in a mix plan.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple
import xml.etree.ElementTree as ET


class MixPlanVisualizer:
    """Generate SVG visualizations of mix plans."""

    def __init__(self, width: int = 1200, height_per_lane: int = 70,
                 transition_lane_height: int = 25, num_lanes: int = 4):
        """Initialize visualizer.

        Args:
            width: SVG width in pixels
            height_per_lane: Height allocated per track lane in pixels
            transition_lane_height: Height for transition lanes between tracks
            num_lanes: Number of parallel lanes for tracks
        """
        self.width = width
        self.height_per_lane = height_per_lane
        self.transition_lane_height = transition_lane_height
        self.num_lanes = num_lanes
        self.padding = 50
        self.timeline_height = 40

    def generate_svg(self, mix_plan: Dict[str, Any], output_path: Path) -> None:
        """Generate SVG visualization of mix plan.

        Args:
            mix_plan: Mix plan dictionary
            output_path: Path to save SVG file
        """
        # Extract data
        metadata = mix_plan.get('metadata', {})
        tracks = mix_plan.get('tracks', [])
        sequence = mix_plan.get('sequence', [])
        transitions = mix_plan.get('transitions', [])

        total_duration = metadata.get('total_duration', 0)
        num_tracks = len(sequence)

        # Calculate dimensions - use lanes with transition spaces
        content_width = self.width - (2 * self.padding)
        # Each lane pair = track lane + transition lane below it
        total_lane_height = (self.height_per_lane + self.transition_lane_height) * self.num_lanes
        height = self.padding * 2 + self.timeline_height + total_lane_height + 20

        # Create SVG root
        svg = ET.Element('svg', {
            'xmlns': 'http://www.w3.org/2000/svg',
            'width': str(self.width),
            'height': str(height),
            'viewBox': f'0 0 {self.width} {height}'
        })

        # Add styles
        self._add_styles(svg)

        # Add title
        self._add_title(svg, metadata, total_duration)

        # Add timeline
        timeline_y = self.padding + 40
        self._add_timeline(svg, total_duration, timeline_y, content_width)

        # Add tracks
        tracks_start_y = timeline_y + self.timeline_height + 20
        track_map = {track['id']: track for track in tracks}
        self._add_tracks(svg, sequence, track_map, transitions, tracks_start_y,
                        total_duration, content_width)

        # Write SVG to file
        tree = ET.ElementTree(svg)
        ET.indent(tree, space='  ')
        tree.write(output_path, encoding='utf-8', xml_declaration=True)

    def _add_styles(self, svg: ET.Element) -> None:
        """Add CSS styles to SVG."""
        style = ET.SubElement(svg, 'style')
        style.text = """
            .title { font: bold 16px sans-serif; fill: #333; }
            .subtitle { font: 11px sans-serif; fill: #666; }
            .timeline-label { font: 9px sans-serif; fill: #666; text-anchor: middle; }
            .track-rect { fill: #4A90E2; stroke: #357ABD; stroke-width: 1.5; rx: 3; }
            .track-label { font: 11px sans-serif; fill: white; font-weight: bold; }
            .track-info { font: 9px sans-serif; fill: white; opacity: 0.85; }
            .track-start-time { font: 8px sans-serif; fill: #666; }
            .transition-lane { fill: #fff9e6; stroke: #e0e0e0; stroke-width: 0.5; }
            .transition { fill: #FFA500; stroke: #ff8800; stroke-width: 1.5; rx: 2; }
            .transition-label { font: 9px sans-serif; fill: #333; font-weight: bold; }
            .timeline-line { stroke: #ddd; stroke-width: 1; }
            .timeline-tick { stroke: #999; stroke-width: 1; }
            .grid-line { stroke: #f0f0f0; stroke-width: 1; stroke-dasharray: 2,2; }
            .lane-line { stroke: #d0d0d0; stroke-width: 1; }
        """

    def _add_title(self, svg: ET.Element, metadata: Dict[str, Any],
                   total_duration: float) -> None:
        """Add title and metadata to SVG."""
        title_text = ET.SubElement(svg, 'text', {
            'x': str(self.padding),
            'y': '25',
            'class': 'title'
        })
        title_text.text = 'Mix Plan Visualization'

        subtitle = ET.SubElement(svg, 'text', {
            'x': str(self.padding),
            'y': '42',
            'class': 'subtitle'
        })
        duration_min = int(total_duration // 60)
        duration_sec = int(total_duration % 60)
        num_tracks = metadata.get('num_tracks', 0)
        subtitle.text = f'{num_tracks} tracks • {duration_min}:{duration_sec:02d} total duration'

    def _add_timeline(self, svg: ET.Element, total_duration: float, y: float,
                     width: float) -> None:
        """Add timeline with time markers."""
        # Main timeline line
        ET.SubElement(svg, 'line', {
            'x1': str(self.padding),
            'y1': str(y),
            'x2': str(self.padding + width),
            'y2': str(y),
            'class': 'timeline-line'
        })

        # Time markers every minute (or appropriate interval)
        interval = self._calculate_time_interval(total_duration)
        current_time = 0

        while current_time <= total_duration:
            x = self.padding + (current_time / total_duration) * width

            # Tick mark
            ET.SubElement(svg, 'line', {
                'x1': str(x),
                'y1': str(y),
                'x2': str(x),
                'y2': str(y + 10),
                'class': 'timeline-tick'
            })

            # Time label
            minutes = int(current_time // 60)
            seconds = int(current_time % 60)
            label = ET.SubElement(svg, 'text', {
                'x': str(x),
                'y': str(y + 25),
                'class': 'timeline-label'
            })
            label.text = f'{minutes}:{seconds:02d}'

            current_time += interval

    def _calculate_time_interval(self, total_duration: float) -> float:
        """Calculate appropriate time interval for markers."""
        if total_duration <= 300:  # 5 minutes
            return 30  # 30 second intervals
        elif total_duration <= 1800:  # 30 minutes
            return 60  # 1 minute intervals
        elif total_duration <= 3600:  # 1 hour
            return 300  # 5 minute intervals
        else:
            return 600  # 10 minute intervals

    def _add_tracks(self, svg: ET.Element, sequence: List[Dict[str, Any]],
                   track_map: Dict[str, Dict[str, Any]],
                   transitions: List[Dict[str, Any]],
                   start_y: float, total_duration: float, width: float) -> None:
        """Add track rectangles with transitions using lane-based layout."""
        # Create transition lookup
        transition_map = {}
        for trans in transitions:
            key = (trans['from_track'], trans['to_track'])
            transition_map[key] = trans

        # Sort sequence by start time
        sorted_sequence = sorted(sequence, key=lambda x: x.get('start_time', 0))

        # Assign tracks to lanes based on time overlaps
        lane_assignments = self._assign_lanes(sorted_sequence, track_map)

        # Draw lane backgrounds (track lanes + transition lanes)
        for lane in range(self.num_lanes):
            # Track lane position
            lane_y = start_y + (lane * (self.height_per_lane + self.transition_lane_height))

            # Track lane separator
            ET.SubElement(svg, 'line', {
                'x1': str(self.padding),
                'y1': str(lane_y - 2),
                'x2': str(self.padding + width),
                'y2': str(lane_y - 2),
                'class': 'lane-line'
            })

            # Transition lane background
            trans_lane_y = lane_y + self.height_per_lane
            ET.SubElement(svg, 'rect', {
                'x': str(self.padding),
                'y': str(trans_lane_y),
                'width': str(width),
                'height': str(self.transition_lane_height),
                'class': 'transition-lane'
            })

        for i, seq_entry in enumerate(sorted_sequence):
            track_id = seq_entry['track_id']
            track = track_map.get(track_id, {})
            start_time = seq_entry.get('start_time', 0)
            track_duration = track.get('duration', 0)

            # Get lane assignment
            lane = lane_assignments.get(i, 0)

            # Calculate position - account for transition lanes
            lane_offset = lane * (self.height_per_lane + self.transition_lane_height)
            y = start_y + lane_offset
            x = self.padding + (start_time / total_duration) * width
            track_width = (track_duration / total_duration) * width

            # Add track rectangle
            rect = ET.SubElement(svg, 'rect', {
                'x': str(x),
                'y': str(y),
                'width': str(track_width),
                'height': str(self.height_per_lane - 5),
                'class': 'track-rect'
            })

            # Add start time label (above track)
            start_min = int(start_time // 60)
            start_sec = int(start_time % 60)
            start_time_label = ET.SubElement(svg, 'text', {
                'x': str(x + 5),
                'y': str(y - 2),
                'class': 'track-start-time'
            })
            start_time_label.text = f'▶ {start_min}:{start_sec:02d}'

            # Add track label (full name)
            label_x = x + 8
            label_y = y + 18
            track_title = track.get('title', track_id)

            label = ET.SubElement(svg, 'text', {
                'x': str(label_x),
                'y': str(label_y),
                'class': 'track-label'
            })
            label.text = track_title

            # Add track info (BPM, key, duration)
            info_y = label_y + 12
            bpm = track.get('bpm', 0)
            key = track.get('key', 'N/A')
            duration_min = int(track_duration // 60)
            duration_sec = int(track_duration % 60)

            info = ET.SubElement(svg, 'text', {
                'x': str(label_x),
                'y': str(info_y),
                'class': 'track-info'
            })
            info.text = f'{bpm:.0f} BPM • {key} • {duration_min}:{duration_sec:02d}'

            # Add transition in its dedicated lane if exists
            if i < len(sorted_sequence) - 1:
                next_track_id = sorted_sequence[i + 1]['track_id']
                trans = transition_map.get((track_id, next_track_id))

                if trans:
                    trans_duration = trans.get('duration', 0)
                    trans_start = start_time + track_duration - trans_duration
                    trans_x = self.padding + (trans_start / total_duration) * width
                    trans_width = (trans_duration / total_duration) * width

                    # Place transition in the transition lane below the current track
                    trans_y = y + self.height_per_lane + 3
                    trans_height = self.transition_lane_height - 6

                    # Draw transition rectangle
                    ET.SubElement(svg, 'rect', {
                        'x': str(trans_x),
                        'y': str(trans_y),
                        'width': str(trans_width),
                        'height': str(trans_height),
                        'class': 'transition'
                    })

                    # Transition label - center in transition lane
                    trans_label_x = trans_x + trans_width / 2
                    trans_label_y = trans_y + trans_height / 2 + 3
                    trans_type = trans.get('type', 'crossfade')

                    # Shorten label if narrow
                    if trans_width < 40:
                        label_text = f'{trans_duration:.0f}s'
                    elif trans_width < 70:
                        label_text = f'{trans_type[:5]} {trans_duration:.1f}s'
                    else:
                        label_text = f'{trans_type} {trans_duration:.1f}s'

                    trans_label = ET.SubElement(svg, 'text', {
                        'x': str(trans_label_x),
                        'y': str(trans_label_y),
                        'class': 'transition-label',
                        'text-anchor': 'middle'
                    })
                    trans_label.text = label_text

    def _assign_lanes(self, sorted_sequence: List[Dict[str, Any]],
                     track_map: Dict[str, Dict[str, Any]]) -> Dict[int, int]:
        """Assign tracks to lanes to minimize vertical space.

        Args:
            sorted_sequence: Tracks sorted by start time
            track_map: Map of track IDs to track data

        Returns:
            Dictionary mapping track index to lane number
        """
        lane_assignments = {}
        lane_end_times = [0.0] * self.num_lanes

        for i, seq_entry in enumerate(sorted_sequence):
            track_id = seq_entry['track_id']
            track = track_map.get(track_id, {})
            start_time = seq_entry.get('start_time', 0)
            duration = track.get('duration', 0)
            end_time = start_time + duration

            # Find the first available lane
            assigned_lane = 0
            for lane in range(self.num_lanes):
                if lane_end_times[lane] <= start_time:
                    assigned_lane = lane
                    break

            # Assign to lane and update end time
            lane_assignments[i] = assigned_lane
            lane_end_times[assigned_lane] = end_time

        return lane_assignments
