#
# Project     OBS Mute Indicator Script
# @author     Bu_Gee
# @license    GPL 3 
# 
# Forked from github.com/dmadison/OBS-Mute-Indicator
# by David Madison
# Copyright (c) 2020 David Madison, License GPL 3
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
#

import obspython as obs


# ------------------------------------------------------------

# Script Properties

debug = True  # default to "True" until overwritten by properties
source_name = ""  # source name to monitor, stored from properties
scene_source_name = ""
invert_show = False # default to "Show" on mute

# Constants

init_state_delay = 1600  # ms before sending initial state (wait for device startup)

# Global Variables

sources_loaded = False  # set to 'True' when sources are presumed loaded
callback_name = None  # source name for the current callback

# ------------------------------------------------------------

# Mute Indicator Functions

def dprint(*input):
	if debug == True:
		print(*input)


def write_output(muted):
	output = "muted" if muted else "unmuted"
	output_terminated = output + '\n'  # adding terminator

	dprint(f"Current state: {output} // Scene Source: {scene_source_name}")
	
	if invert_show:
		toggle = not muted
	else:
		toggle = muted

	show_source = obs.obs_get_source_by_name(scene_source_name)
	obs.obs_source_set_enabled(show_source, toggle)
	obs.obs_source_release(show_source)
	

def send_initial_state():
	muted = get_muted(source_name)
	dprint("Sending initial state (startup delayed {:d} ms)".format(init_state_delay))
	write_output(muted)
	obs.remove_current_callback()  # remove this one-shot timer


def get_muted(sn):
	source = obs.obs_get_source_by_name(sn)

	if source is None:
		return None

	muted = obs.obs_source_muted(source)
	obs.obs_source_release(source)

	return muted


def mute_callback(calldata):
	muted = obs.calldata_bool(calldata, "muted")  # true if muted, false if not
	write_output(muted)


def test_mute(prop, props):
	write_output(True)


def test_unmute(prop, props):
	write_output(False)


def create_muted_callback(sn):
	global callback_name

	if sn is None or sn == callback_name:
		return False # source hasn't changed or callback is already set

	if callback_name is not None:
		remove_muted_callback(callback_name)

	source = obs.obs_get_source_by_name(sn)

	if source is None:
		if sources_loaded:  # don't print if sources are still loading
			dprint("ERROR: Could not create callback for", sn)
		return False

	handler = obs.obs_source_get_signal_handler(source)
	obs.signal_handler_connect(handler, "mute", mute_callback)
	callback_name = sn  # save name for future reference
	dprint("Added callback for \"{:s}\"".format(obs.obs_source_get_name(source)))

	obs.timer_add(send_initial_state, init_state_delay)  # send the initial state

	obs.obs_source_release(source)

	return True


def remove_muted_callback(sn):
	if sn is None:
		return False # no callback is set

	source = obs.obs_get_source_by_name(sn)

	if source is None:
		dprint("ERROR: Could not remove callback for", sn)
		return False

	handler = obs.obs_source_get_signal_handler(source)
	obs.signal_handler_disconnect(handler, "mute", mute_callback)
	dprint("Removed callback for \"{:s}\"".format(obs.obs_source_get_name(source)))

	obs.obs_source_release(source)

	return True


def list_audio_sources():
	audio_sources = []
	sources = obs.obs_enum_sources()

	for source in sources:
		if obs.obs_source_get_type(source) == obs.OBS_SOURCE_TYPE_INPUT:
			# output flag bit field: https://obsproject.com/docs/reference-sources.html?highlight=sources#c.obs_source_info.output_flags
			capabilities = obs.obs_source_get_output_flags(source)

			has_audio = capabilities & obs.OBS_SOURCE_AUDIO
			# has_video = capabilities & obs.OBS_SOURCE_VIDEO
			# composite = capabilities & obs.OBS_SOURCE_COMPOSITE

			if has_audio:
				audio_sources.append(obs.obs_source_get_name(source))

	obs.source_list_release(sources)

	return audio_sources


def source_loading():
	global sources_loaded

	source = obs.obs_get_source_by_name(source_name)

	if source and create_muted_callback(source_name):
		sources_loaded = True  #sources loaded, no need for this anymore
		obs.remove_current_callback()  # delete this timer
	else:
		dprint("Waiting to load sources...")

	obs.obs_source_release(source)
	

# ------------------------------------------------------------
# OBS Sources

def list_scene_sources():
    """
    Multiple ways to retrieve sources in OBS Python scripting
    """
    # Method 1: Iterate through sources
    sources = []
    source_list = obs.obs_enum_sources()
    if source_list:
        for source in source_list:
            # Get source name
            source_name = obs.obs_source_get_name(source)
            # Get source type
            source_type = obs.obs_source_get_type(source)
            
            # Optional: Convert type to readable string
            type_names = {
                obs.OBS_SOURCE_TYPE_INPUT: "Input",
                obs.OBS_SOURCE_TYPE_FILTER: "Filter",
                obs.OBS_SOURCE_TYPE_TRANSITION: "Transition",
                obs.OBS_SOURCE_TYPE_SCENE: "Scene"
            }
            
            sources.append({
                'name': source_name,
                'type': type_names.get(source_type, "Unknown")
            })
        
        # IMPORTANT: Always release the source list
        obs.source_list_release(source_list)
    
    return sources

def print_sources():
    """
    Practical example of listing sources
    """
    all_sources = list_scene_sources()
    for source in all_sources:
        print(f"Source Name: {source['name']}, Type: {source['type']}")


# ------------------------------------------------------------

# OBS Script Functions

def script_description():
	return "<b>OBS Screen Mute Indicator Script</b>" + \
			"<hr>" + \
			"Python script for enabling/disabling visibility of an input source based on the \"mute\" state of an audio source." + \
			"<br/><br/>" + \
			"Copyright ©2026, Bu_Gee<br/>" + \
			"Based on code Copyright ©2020, David Madison" + \
			"<br/><br/>" + \
			"License: GPL 3" + \
			"<br/><br/>" + \
			"github.com/bu-gee/OBS-Mute-Indicator"


def script_update(settings):
	global debug, source_name, scene_source_name, invert_show

	debug = obs.obs_data_get_bool(settings, "debug")  # for printing debug messages
	invert_show = obs.obs_data_get_bool(settings, "invert_show")  # for printing debug messages

	scene_source_name = obs.obs_data_get_string(settings, "scene_source")
	source_name = obs.obs_data_get_string(settings, "source")

	if sources_loaded:
		create_muted_callback(source_name)  # create 'muted' callback for source


def script_properties():
	props = obs.obs_properties_create()

	# Create list of audio sources and add them to properties list
	audio_sources = list_audio_sources()

	source_list = obs.obs_properties_add_list(props, "source", "Audio Source", obs.OBS_COMBO_TYPE_LIST, obs.OBS_COMBO_FORMAT_STRING)

	for name in audio_sources:
		obs.obs_property_list_add_string(source_list, name, name)

    # Scene Sources
	scene_sources = list_scene_sources()
	
	scene_source_list = obs.obs_properties_add_list(props, "scene_source", "Scene Source", obs.OBS_COMBO_TYPE_LIST, obs.OBS_COMBO_FORMAT_STRING)
	
	for s in scene_sources:
		obs.obs_property_list_add_string(scene_source_list, f"{s['name']} ({s['type']})", s['name'])
	#print_sources()

    # Allow inverting of hide/show:
	obs.obs_properties_add_bool(props, "invert_show", "Hide on Mute (Off: Show on Mute)")

	# Add testing buttons and debug toggle
	obs.obs_properties_add_button(props, "test_mute", "Test Mute Message", test_mute)
	obs.obs_properties_add_button(props, "test_unmute", "Test Unmute Message", test_unmute)

	obs.obs_properties_add_bool(props, "debug", "Print Debug Messages")

	return props


def script_load(settings):
	obs.timer_add(source_loading, 10)  # brute force - try to load sources every 10 ms until the callback is created
	dprint("OBS Mute Indicator Script Loaded")


def script_unload():
	obs.timer_remove(source_loading)
	obs.timer_remove(send_initial_state)

	remove_muted_callback(callback_name)  # remove the callback if it exists
	dprint("OBS Mute Indicator Script Unloaded. Goodbye! <3")
