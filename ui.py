import bpy
from bpy.types import Panel
from bpy.utils import register_class, unregister_class

class BRUSHCOLOR_PT_tools_panel(Panel):
    """Brush Color Controller Tools Panel"""
    bl_label = "Brush Color Controller"
    bl_idname = "BRUSHCOLOR_PT_tools_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Tool'
    bl_context = "paint_common"
    
    @classmethod
    def poll(cls, context):
        # Show in paint modes and when tool settings are available
        return (context.mode in {'PAINT_VERTEX', 'PAINT_WEIGHT', 'PAINT_TEXTURE', 'SCULPT'} and
                hasattr(context.scene, 'tool_settings') and
                hasattr(context.scene.tool_settings, 'unified_paint_settings'))
    
    def draw(self, context):
        layout = self.layout
        
        # Current brush color display
        box = layout.box()
        box.label(text="Current Brush Color", icon='BRUSH_DATA')
        
        try:
            current_color = context.scene.tool_settings.unified_paint_settings.color
            # Display color as a rectangle
            row = box.row()
            row.template_color_picker(current_color, value=current_color, lock=False)
            
            # Display RGB values
            col = box.column(align=True)
            col.label(text=f"R: {current_color[0]:.3f}")
            col.label(text=f"G: {current_color[1]:.3f}")
            col.label(text=f"B: {current_color[2]:.3f}")
            
        except:
            box.label(text="No brush color available", icon='ERROR')
        
        # Instructions
        box = layout.box()
        box.label(text="Quick Color Control", icon='MOUSE_MOVE')
        
        col = box.column()
        col.label(text="Hold Ctrl + RMB and drag:")
        col.label(text="• Up/Down: Value")
        col.label(text="• Left/Right: Saturation")
        col.label(text="Hold Alt + RMB and drag:")
        col.label(text="• Left/Right: Hue")
        
        # Manual color adjustment buttons
        box = layout.box()
        box.label(text="Manual Adjustment", icon='COLOR')
        
        col = box.column(align=True)
        row = col.row(align=True)
        row.operator("brushcolor.adjust_value", text="Value +", icon='TRIA_UP').direction = 1
        row.operator("brushcolor.adjust_value", text="Value -", icon='TRIA_DOWN').direction = -1
        
        row = col.row(align=True)
        row.operator("brushcolor.adjust_saturation", text="Sat +", icon='TRIA_RIGHT').direction = 1
        row.operator("brushcolor.adjust_saturation", text="Sat -", icon='TRIA_LEFT').direction = -1
        
        row = col.row(align=True)
        row.operator("brushcolor.adjust_hue", text="Hue +", icon='TRIA_RIGHT').direction = 1
        row.operator("brushcolor.adjust_hue", text="Hue -", icon='TRIA_LEFT').direction = -1

def register():
    register_class(BRUSHCOLOR_PT_tools_panel)

def unregister():
    unregister_class(BRUSHCOLOR_PT_tools_panel)
