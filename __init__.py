bl_info = {
    "name": "Brush Color Controller",
    "author": "aaron fang",
    "version": (1, 0, 0),
    "blender": (4, 5, 0),
    "location": "View3D > Tool Settings",
    "description": "Control brush color with Ctrl+RMB and Alt+RMB mouse movements",
    "warning": "",
    "doc_url": "",
    "category": "Paint",
}

import bpy
from bpy.props import FloatProperty, StringProperty, BoolProperty, EnumProperty
from bpy.types import AddonPreferences, KeyMapItem
from . import operators
from . import ui

# Available keys for hotkey selection
AVAILABLE_KEYS = [
    ('LEFTMOUSE', 'Left Mouse', 'Left mouse button'),
    ('RIGHTMOUSE', 'Right Mouse', 'Right mouse button'),
    ('MIDDLEMOUSE', 'Middle Mouse', 'Middle mouse button'),
    ('MOUSE4', 'Mouse 4', 'Mouse button 4'),
    ('MOUSE5', 'Mouse 5', 'Mouse button 5'),
    ('MOUSE6', 'Mouse 6', 'Mouse button 6'),
    ('MOUSE7', 'Mouse 7', 'Mouse button 7'),
    ('A', 'A', 'A key'),
    ('B', 'B', 'B key'),
    ('C', 'C', 'C key'),
    ('D', 'D', 'D key'),
    ('E', 'E', 'E key'),
    ('F', 'F', 'F key'),
    ('G', 'G', 'G key'),
    ('H', 'H', 'H key'),
    ('I', 'I', 'I key'),
    ('J', 'J', 'J key'),
    ('K', 'K', 'K key'),
    ('L', 'L', 'L key'),
    ('M', 'M', 'M key'),
    ('N', 'N', 'N key'),
    ('O', 'O', 'O key'),
    ('P', 'P', 'P key'),
    ('Q', 'Q', 'Q key'),
    ('R', 'R', 'R key'),
    ('S', 'S', 'S key'),
    ('T', 'T', 'T key'),
    ('U', 'U', 'U key'),
    ('V', 'V', 'V key'),
    ('W', 'W', 'W key'),
    ('X', 'X', 'X key'),
    ('Y', 'Y', 'Y key'),
    ('Z', 'Z', 'Z key'),
    ('ZERO', '0', '0 key'),
    ('ONE', '1', '1 key'),
    ('TWO', '2', '2 key'),
    ('THREE', '3', '3 key'),
    ('FOUR', '4', '4 key'),
    ('FIVE', '5', '5 key'),
    ('SIX', '6', '6 key'),
    ('SEVEN', '7', '7 key'),
    ('EIGHT', '8', '8 key'),
    ('NINE', '9', '9 key'),
    ('F1', 'F1', 'F1 function key'),
    ('F2', 'F2', 'F2 function key'),
    ('F3', 'F3', 'F3 function key'),
    ('F4', 'F4', 'F4 function key'),
    ('F5', 'F5', 'F5 function key'),
    ('F6', 'F6', 'F6 function key'),
    ('F7', 'F7', 'F7 function key'),
    ('F8', 'F8', 'F8 function key'),
    ('F9', 'F9', 'F9 function key'),
    ('F10', 'F10', 'F10 function key'),
    ('F11', 'F11', 'F11 function key'),
    ('F12', 'F12', 'F12 function key'),
    ('SPACE', 'Space', 'Spacebar'),
    ('TAB', 'Tab', 'Tab key'),
    ('RET', 'Enter', 'Enter/Return key'),
    ('ESC', 'Escape', 'Escape key'),
    ('BACK_SPACE', 'Backspace', 'Backspace key'),
    ('DEL', 'Delete', 'Delete key'),
    ('HOME', 'Home', 'Home key'),
    ('END', 'End', 'End key'),
    ('PAGE_UP', 'Page Up', 'Page Up key'),
    ('PAGE_DOWN', 'Page Down', 'Page Down key'),
    ('UP_ARROW', 'Up Arrow', 'Up arrow key'),
    ('DOWN_ARROW', 'Down Arrow', 'Down arrow key'),
    ('LEFT_ARROW', 'Left Arrow', 'Left arrow key'),
    ('RIGHT_ARROW', 'Right Arrow', 'Right arrow key'),
]

class BrushColorControllerPreferences(AddonPreferences):
    bl_idname = __package__
    
    # Sensitivity settings for different color components
    value_sensitivity: FloatProperty(
        name="Value Sensitivity",
        description="Sensitivity for value changes (Ctrl+RMB up/down)",
        default=0.01,
        min=0.001,
        max=0.1,
        step=0.001,
        precision=3
    )
    
    saturation_sensitivity: FloatProperty(
        name="Saturation Sensitivity",
        description="Sensitivity for saturation changes (Ctrl+RMB left/right)",
        default=0.01,
        min=0.001,
        max=0.1,
        step=0.001,
        precision=3
    )
    
    hue_sensitivity: FloatProperty(
        name="Hue Sensitivity",
        description="Sensitivity for hue changes (Alt+RMB left/right)",
        default=0.01,
        min=0.001,
        max=0.1,
        step=0.001,
        precision=3
    )
    
    # Display settings
    show_value_display: bpy.props.BoolProperty(
        name="Show Value Display",
        description="Show changing values near mouse cursor during adjustment",
        default=True
    )
    
    show_color_swatch: bpy.props.BoolProperty(
        name="Show Color Swatch",
        description="Show current color swatch below value display",
        default=True
    )
    
    display_font_size: bpy.props.IntProperty(
        name="Display Font Size",
        description="Font size for the value display",
        default=16,
        min=8,
        max=32
    )
    
    # Display offset settings
    display_offset_x: bpy.props.IntProperty(
        name="Display Offset X",
        description="Horizontal offset of display from mouse cursor (positive = right, negative = left)",
        default=20,
        min=-100,
        max=100,
        step=1
    )
    
    display_offset_y: bpy.props.IntProperty(
        name="Display Offset Y",
        description="Vertical offset of display from mouse cursor (positive = down, negative = up)",
        default=20,
        min=-100,
        max=100,
        step=1
    )
    
    # Movement deadzone settings
    movement_deadzone: bpy.props.IntProperty(
        name="Movement Deadzone",
        description="Minimum pixel movement required to trigger color changes (reduces accidental adjustments)",
        default=2,
        min=0,
        max=10,
        step=1
    )
    
    def update_keymaps(self, context):
        """Update keymaps when hotkey settings change"""
        try:
            # Remove old keymaps
            operators.remove_keymaps()
            # Add new keymaps
            operators.add_keymaps()
            print("Hotkeys updated successfully")
        except Exception as e:
            print(f"Error updating keymaps: {e}")
    
    # Hotkey settings
    value_sat_key: EnumProperty(
        name="Value/Saturation Key",
        description="Key for value and saturation adjustment",
        items=AVAILABLE_KEYS,
        default='RIGHTMOUSE',
        update=update_keymaps
    )
    
    value_sat_ctrl: BoolProperty(
        name="Ctrl Modifier",
        description="Use Ctrl modifier for value and saturation adjustment",
        default=True,
        update=update_keymaps
    )
    
    value_sat_alt: BoolProperty(
        name="Alt Modifier",
        description="Use Alt modifier for value and saturation adjustment",
        default=False,
        update=update_keymaps
    )
    
    value_sat_shift: BoolProperty(
        name="Shift Modifier",
        description="Use Shift modifier for value and saturation adjustment",
        default=False,
        update=update_keymaps
    )
    
    hue_key: EnumProperty(
        name="Hue Key",
        description="Key for hue adjustment",
        items=AVAILABLE_KEYS,
        default='RIGHTMOUSE',
        update=update_keymaps
    )
    
    hue_ctrl: BoolProperty(
        name="Ctrl Modifier",
        description="Use Ctrl modifier for hue adjustment",
        default=False,
        update=update_keymaps
    )
    
    hue_alt: BoolProperty(
        name="Alt Modifier",
        description="Use Alt modifier for hue adjustment",
        default=True,
        update=update_keymaps
    )
    
    hue_shift: BoolProperty(
        name="Shift Modifier",
        description="Use Shift modifier for hue adjustment",
        default=False,
        update=update_keymaps
    )
    
    def get_key_display_name(self, key_enum):
        """Get human-readable name for key enum"""
        for key_tuple in AVAILABLE_KEYS:
            if key_tuple[0] == key_enum:
                return key_tuple[1]
        return key_enum
    
    def draw(self, context):
        """Draw the preferences UI"""
        layout = self.layout
        
        # Sensitivity settings
        box = layout.box()
        box.label(text="Sensitivity Settings", icon='SETTINGS')
        
        col = box.column(align=True)
        col.prop(self, "value_sensitivity", text="Value Sensitivity")
        col.prop(self, "saturation_sensitivity", text="Saturation Sensitivity")
        col.prop(self, "hue_sensitivity", text="Hue Sensitivity")
        
        # Display settings
        box = layout.box()
        box.label(text="Display Settings", icon='VIEWZOOM')
        
        col = box.column(align=True)
        col.prop(self, "show_value_display", text="Show Value Display")
        col.prop(self, "show_color_swatch", text="Show Color Swatch")
        col.prop(self, "display_font_size", text="Font Size")
        
        # Display offset controls
        col = box.column(align=True)
        col.label(text="Display Position Offset:")
        row = col.row()
        row.prop(self, "display_offset_x", text="X Offset")
        row.prop(self, "display_offset_y", text="Y Offset")
        
        # Movement deadzone settings
        box = layout.box()
        box.label(text="Movement Settings", icon='MOUSE_MOVE')
        col = box.column(align=True)
        col.prop(self, "movement_deadzone", text="Movement Deadzone")
        col.label(text="Higher values reduce accidental adjustments")
        
        # Hotkey settings
        box = layout.box()
        box.label(text="Hotkey Settings", icon='KEYINGSET')
        
        # Value/Saturation hotkey
        col = box.column()
        col.label(text="Value & Saturation Adjustment:")
        row = col.row()
        row.prop(self, "value_sat_key", text="Key")
        row.prop(self, "value_sat_ctrl", text="Ctrl")
        row.prop(self, "value_sat_alt", text="Alt")
        row.prop(self, "value_sat_shift", text="Shift")
        
        # Show current hotkey combination
        current_vs = []
        if self.value_sat_ctrl: current_vs.append("Ctrl")
        if self.value_sat_alt: current_vs.append("Alt")
        if self.value_sat_shift: current_vs.append("Shift")
        current_vs.append(self.get_key_display_name(self.value_sat_key))
        col.label(text=f"Current: {' + '.join(current_vs)}")
        
        # Hue hotkey
        col = box.column()
        col.label(text="Hue Adjustment:")
        row = col.row()
        row.prop(self, "hue_key", text="Key")
        row.prop(self, "hue_ctrl", text="Ctrl")
        row.prop(self, "hue_alt", text="Alt")
        row.prop(self, "hue_shift", text="Shift")
        
        # Show current hotkey combination
        current_hue = []
        if self.hue_ctrl: current_hue.append("Ctrl")
        if self.hue_alt: current_hue.append("Alt")
        if self.hue_shift: current_hue.append("Shift")
        current_hue.append(self.get_key_display_name(self.hue_key))
        col.label(text=f"Current: {' + '.join(current_hue)}")
        
        # Update and Reset buttons
        col = box.column()
        row = col.row()
        row.operator("brushcolor.update_hotkeys", text="Update Hotkeys", icon='FILE_REFRESH')
        row.operator("brushcolor.reset_hotkeys", text="Reset to Defaults", icon='LOOP_BACK')
        
        # Instructions
        box = layout.box()
        box.label(text="Usage Instructions", icon='INFO')
        
        col = box.column()
        col.label(text="• Value/Saturation: Adjust saturation (left/right) and value (up/down)")
        col.label(text="• Hue: Adjust hue (left/right)")
        col.label(text="• Adjust sensitivity values above to control change speed")
        col.label(text="• Enable/disable value display and adjust font size")
        col.label(text="• Customize hotkeys in the Hotkey Settings section above")

class BRUSHCOLOR_OT_update_hotkeys(bpy.types.Operator):
    """Update hotkey bindings"""
    bl_idname = "brushcolor.update_hotkeys"
    bl_label = "Update Hotkeys"
    bl_description = "Update the hotkey bindings with current settings"
    
    def execute(self, context):
        try:
            # Remove old keymaps
            operators.remove_keymaps()
            # Add new keymaps
            operators.add_keymaps()
            self.report({'INFO'}, "Hotkeys updated successfully!")
        except Exception as e:
            self.report({'ERROR'}, f"Failed to update hotkeys: {str(e)}")
            return {'CANCELLED'}
        return {'FINISHED'}

class BRUSHCOLOR_OT_reset_hotkeys(bpy.types.Operator):
    """Reset hotkeys to default values"""
    bl_idname = "brushcolor.reset_hotkeys"
    bl_label = "Reset Hotkeys"
    bl_description = "Reset hotkey bindings to default values"
    
    def execute(self, context):
        try:
            prefs = context.preferences.addons.get('brush_color_controller', None)
            if prefs:
                # Reset to defaults
                prefs.preferences.value_sat_key = 'RIGHTMOUSE'
                prefs.preferences.value_sat_ctrl = True
                prefs.preferences.value_sat_alt = False
                prefs.preferences.value_sat_shift = False
                prefs.preferences.hue_key = 'RIGHTMOUSE'
                prefs.preferences.hue_ctrl = False
                prefs.preferences.hue_alt = True
                prefs.preferences.hue_shift = False
                
                # Update keymaps
                operators.remove_keymaps()
                operators.add_keymaps()
                
                self.report({'INFO'}, "Hotkeys reset to defaults!")
            else:
                self.report({'ERROR'}, "Could not find addon preferences!")
                return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, f"Failed to reset hotkeys: {str(e)}")
            return {'CANCELLED'}
        return {'FINISHED'}

def register():
    bpy.utils.register_class(BrushColorControllerPreferences)
    bpy.utils.register_class(BRUSHCOLOR_OT_update_hotkeys)
    bpy.utils.register_class(BRUSHCOLOR_OT_reset_hotkeys)
    operators.register()
    ui.register()

def unregister():
    ui.unregister()
    operators.unregister()
    bpy.utils.unregister_class(BRUSHCOLOR_OT_reset_hotkeys)
    bpy.utils.unregister_class(BRUSHCOLOR_OT_update_hotkeys)
    bpy.utils.unregister_class(BrushColorControllerPreferences)

if __name__ == "__main__":
    register()
