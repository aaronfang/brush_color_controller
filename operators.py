import bpy
import bpy.types
import bpy.ops
import colorsys
import blf
import gpu
from gpu_extras.batch import batch_for_shader
from bpy.types import Operator
from bpy.props import IntProperty, FloatProperty
import bpy.app.handlers

# Shader code for drawing
vertex_shader = '''
    uniform mat4 ModelViewProjectionMatrix;
    in vec2 pos;
    in vec4 color;
    out vec4 col;
    void main() {
        gl_Position = ModelViewProjectionMatrix * vec4(pos, 0.0, 1.0);
        col = color;
    }
'''

fragment_shader = '''
    in vec4 col;
    out vec4 out_Color;
    void main() {
        out_Color = col;
    }
'''

def draw_value_display(self, context):
    """Draw value display and color swatch near mouse cursor"""
    if not hasattr(self, 'show_display') or not self.show_display:
        print("draw_value_display: show_display is False")
        return
    
    # Get current mouse position
    if not hasattr(self, 'cur'):
        print("draw_value_display: no cur attribute")
        return
    
    # Get display settings from preferences
    prefs = context.preferences.addons.get('brush_color_controller', None)
    if not prefs:
        print("draw_value_display: no preferences found")
        return
    
    show_display = prefs.preferences.show_value_display
    font_size = prefs.preferences.display_font_size
    show_color_swatch = prefs.preferences.show_color_swatch
    display_offset_x = prefs.preferences.display_offset_x
    display_offset_y = prefs.preferences.display_offset_y
    
    # Debug info removed for clean console
    
    # Get current brush color for color swatch
    # Note: UI framebuffer is sRGB. Blender will apply sRGB encoding on write.
    # The brush color coming from UI is in sRGB. To avoid double-encoding,
    # convert it to linear before passing to the shader.
    def _srgb_to_linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    
    try:
        current_color = context.scene.tool_settings.unified_paint_settings.color
        # Convert sRGB brush color to linear for correct UI framebuffer output
        current_rgb = (
            _srgb_to_linear(current_color[0]),
            _srgb_to_linear(current_color[1]),
            _srgb_to_linear(current_color[2])
        )
    except:
        current_rgb = (1.0, 1.0, 1.0)  # Fallback to white (already linear)
    
    # Prepare text to display
    text = ""
    
    # Only prepare text if value display is enabled
    if show_display:
        # Determine display mode
        display_kind = getattr(self, 'display_kind', None)
        
        # Fallback: infer from available attributes if not set
        if display_kind is None:
            if hasattr(self, 'hue_sensitivity') and not hasattr(self, 'value_sensitivity'):
                display_kind = 'hue'
            elif hasattr(self, 'value_sensitivity') and hasattr(self, 'saturation_sensitivity'):
                display_kind = 'value_sat'
        
        # Use stored values if available
        if display_kind == 'hue':
            current_value = getattr(self, 'current_value', None)
            if isinstance(current_value, (int, float)):
                text = f"Hue: {current_value:.3f}"
        elif display_kind == 'value_sat':
            current_sat = getattr(self, 'current_sat', None)
            current_val = getattr(self, 'current_val', None)
            if isinstance(current_sat, (int, float)) and isinstance(current_val, (int, float)):
                text = f"Sat: {current_sat:.3f}\nVal: {current_val:.3f}"
        
        # If no text prepared yet, compute from current brush color
        if not text:
            try:
                current_color = context.scene.tool_settings.unified_paint_settings.color
                h, s, v = colorsys.rgb_to_hsv(current_color[0], current_color[1], current_color[2])
                if display_kind == 'hue':
                    text = f"Hue: {h:.3f}"
                elif display_kind == 'value_sat':
                    text = f"Sat: {s:.3f}\nVal: {v:.3f}"
                else:
                    # Default fallback if kind unknown: show HSV
                    text = f"H: {h:.3f} S: {s:.3f} V: {v:.3f}"
            except Exception as e:
                print(f"draw_value_display: error getting current color: {e}")
                text = ""
    
    # Check if we have anything to display (text or color swatch)
    if not text and not show_color_swatch:
        print("draw_value_display: nothing to display")
        return
    
    # Set font properties
    font_id = 0
    blf.size(font_id, font_size)
    blf.color(font_id, 1.0, 1.0, 1.0, 1.0)  # White text
    
    # Calculate positions using offset from preferences
    xpos = self.cur[0] + display_offset_x
    ypos = self.cur[1] + display_offset_y
    
    # Draw background rectangle
    text_dimensions = blf.dimensions(font_id, text)
    text_width = text_dimensions[0]
    text_height = text_dimensions[1]
    
    # Calculate dimensions for color swatch (if enabled)
    swatch_height = 40 if show_color_swatch else 0  # Double height as requested
    swatch_width = 120 if show_color_swatch else 0  # Double width as requested
    
    # Calculate total dimensions
    if text:
        total_width = max(text_width, swatch_width) + 10  # 10px padding
        total_height = text_height + (swatch_height + 10 if show_color_swatch else 0)  # 10px spacing if swatch enabled
    else:
        # Only color swatch, no text
        total_width = swatch_width + 10  # 10px padding
        total_height = swatch_height + 10  # 10px padding
    
    # Create background rectangle vertices
    vertices = [
        (xpos - 5, ypos - 5),
        (xpos + total_width + 5, ypos - 5),
        (xpos + total_width + 5, ypos + total_height + 5),
        (xpos - 5, ypos + total_height + 5)
    ]
    
    colors = [(0.0, 0.0, 0.0, 0.8)] * 4  # Semi-transparent black
    
    indices = [(0, 1, 2), (2, 3, 0)]
    
    # Draw background
    try:
        shader = gpu.types.GPUShader(vertex_shader, fragment_shader)
        batch = batch_for_shader(shader, 'TRIS', {"pos": vertices, "color": colors}, indices=indices)
        
        gpu.state.blend_set('ALPHA')
        shader.bind()
        shader.uniform_float("ModelViewProjectionMatrix", gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix())
        batch.draw(shader)
        gpu.state.blend_set('NONE')
    except Exception as e:
        print(f"GPU drawing error: {e}")
        gpu.state.blend_set('NONE')
    
    # Draw color swatch (below text or centered if no text) - only if enabled
    if show_color_swatch:
        if text:
            # Center the swatch horizontally below the text
            swatch_x = xpos + (total_width - swatch_width) // 2
            swatch_y = ypos + text_height + 5  # 5px below text
        else:
            # Center the swatch horizontally and vertically if no text
            swatch_x = xpos + (total_width - swatch_width) // 2
            swatch_y = ypos + (total_height - swatch_height) // 2
        
        # Color swatch background (white border)
        swatch_bg_vertices = [
            (swatch_x - 2, swatch_y - 2),
            (swatch_x + swatch_width + 2, swatch_y - 2),
            (swatch_x + swatch_width + 2, swatch_y + swatch_height + 2),
            (swatch_x - 2, swatch_y + swatch_height + 2)
        ]
        
        swatch_bg_colors = [(1.0, 1.0, 1.0, 1.0)] * 4  # White border
        
        try:
            batch_bg = batch_for_shader(shader, 'TRIS', {"pos": swatch_bg_vertices, "color": swatch_bg_colors}, indices=indices)
            gpu.state.blend_set('ALPHA')
            shader.bind()
            shader.uniform_float("ModelViewProjectionMatrix", gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix())
            batch_bg.draw(shader)
            gpu.state.blend_set('NONE')
        except Exception as e:
            print(f"GPU swatch background error: {e}")
            gpu.state.blend_set('NONE')
        
        # Color swatch (current color)
        swatch_vertices = [
            (swatch_x, swatch_y),
            (swatch_x + swatch_width, swatch_y),
            (swatch_x + swatch_width, swatch_y + swatch_height),
            (swatch_x, swatch_y + swatch_height)
        ]
        
        swatch_colors = [current_rgb + (1.0,)] * 4  # Current color with alpha
        
        try:
            batch_swatch = batch_for_shader(shader, 'TRIS', {"pos": swatch_vertices, "color": swatch_colors}, indices=indices)
            gpu.state.blend_set('ALPHA')
            shader.bind()
            shader.uniform_float("ModelViewProjectionMatrix", gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix())
            batch_swatch.draw(shader)
            gpu.state.blend_set('NONE')
        except Exception as e:
            print(f"GPU swatch error: {e}")
            gpu.state.blend_set('NONE')
    
    # Draw text (only if there is text to display)
    if text:
        blf.position(font_id, xpos, ypos, 0)
        blf.draw(font_id, text)

class BRUSHCOLOR_OT_adjust_hue(Operator):
    """Adjust brush color hue with mouse movement"""
    bl_idname = "brushcolor.adjust_hue"
    bl_label = "Adjust Hue"
    bl_description = "Adjust brush color hue with mouse movement"
    
    # Mouse movement properties
    mouse_x: IntProperty()
    mouse_y: IntProperty()
    last_mouse_x: IntProperty()
    last_mouse_y: IntProperty()
    
    # Color change tracking
    color_changed: bpy.props.BoolProperty(default=False)
    
    # Sensitivity settings
    hue_sensitivity: bpy.props.FloatProperty(default=0.01, min=0.001, max=0.1)
    movement_deadzone: bpy.props.IntProperty(default=2, min=0, max=10)
    
    def modal(self, context, event):
        # Get current brush color
        try:
            current_color = context.scene.tool_settings.unified_paint_settings.color
        except:
            # Fallback if unified paint settings not available
            return {'CANCELLED'}
        
        # Convert RGB to HSV
        h, s, v = colorsys.rgb_to_hsv(current_color[0], current_color[1], current_color[2])
        
        # Get preferences for sensitivity and deadzone
        prefs = context.preferences.addons.get(__package__, None)
        if prefs:
            self.hue_sensitivity = prefs.preferences.hue_sensitivity
            self.movement_deadzone = prefs.preferences.movement_deadzone
        
        # Handle mouse movement
        if event.type == 'MOUSEMOVE':
            # Calculate mouse movement delta
            delta_x = event.mouse_x - self.last_mouse_x
            delta_y = event.mouse_y - self.last_mouse_y
            
            # Store current mouse position for display
            self.cur = (event.mouse_x, event.mouse_y)
            
            # Only change hue if horizontal movement is significant (reduces vertical drift)
            if abs(delta_x) > self.movement_deadzone:
                # Convert delta to hue change
                hue_delta = delta_x * self.hue_sensitivity
                h = (h + hue_delta) % 1.0
                self.color_changed = True
                # Store current values for display
                self.current_value = h
                self.current_sat = s
                self.current_val = v
            
            # Update brush color if changed
            if self.color_changed:
                # Convert HSV back to RGB
                new_r, new_g, new_b = colorsys.hsv_to_rgb(h, s, v)
                context.scene.tool_settings.unified_paint_settings.color = (new_r, new_g, new_b)
                self.color_changed = False
            
            # Update last mouse position
            self.last_mouse_x = event.mouse_x
            self.last_mouse_y = event.mouse_y
            
            # Redraw to show value display
            context.area.tag_redraw()
        
        # Handle mouse button release
        elif event.type == 'RIGHTMOUSE' and event.value == 'RELEASE':
            # Remove draw handler
            if hasattr(self, '_handle'):
                context.space_data.draw_handler_remove(self._handle, 'WINDOW')
                del self._handle
            return {'FINISHED'}
        
        # Handle escape key
        elif event.type == 'ESC':
            # Remove draw handler
            if hasattr(self, '_handle'):
                context.space_data.draw_handler_remove(self._handle, 'WINDOW')
                del self._handle
            return {'CANCELLED'}
        
        return {'RUNNING_MODAL'}
    
    def invoke(self, context, event):
        # Debug info removed for clean console
        
        # Initialize mouse position
        self.mouse_x = event.mouse_x
        self.mouse_y = event.mouse_y
        self.last_mouse_x = event.mouse_x
        self.last_mouse_y = event.mouse_y
        self.color_changed = False
        
        # Initialize display properties
        self.cur = (event.mouse_x, event.mouse_y)
        self.show_display = True
        
        # Get current color values for display
        try:
            current_color = context.scene.tool_settings.unified_paint_settings.color
            h, s, v = colorsys.rgb_to_hsv(current_color[0], current_color[1], current_color[2])
            self.current_value = h
            self.current_sat = s
            self.current_val = v
            # Debug info removed for clean console
        except Exception as e:
            self.current_value = 0.0
            self.current_sat = 0.0
            self.current_val = 0.0
            # Debug info removed for clean console
        
        # Explicitly mark display kind
        self.display_kind = 'hue'

        # Add draw handler for value display
        self._handle = context.space_data.draw_handler_add(draw_value_display, (self, context), 'WINDOW', 'POST_PIXEL')
        
        # Start modal operation
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

class BRUSHCOLOR_OT_adjust_value_saturation(Operator):
    """Adjust brush color value and saturation with mouse movement"""
    bl_idname = "brushcolor.adjust_value_saturation"
    bl_label = "Adjust Value & Saturation"
    bl_description = "Adjust brush color value and saturation with mouse movement"
    
    # Mouse movement properties
    mouse_x: IntProperty()
    mouse_y: IntProperty()
    last_mouse_x: IntProperty()
    last_mouse_y: IntProperty()
    
    # Color change tracking
    color_changed: bpy.props.BoolProperty(default=False)
    
    # Sensitivity settings
    value_sensitivity: bpy.props.FloatProperty(default=0.01, min=0.001, max=0.1)
    saturation_sensitivity: bpy.props.FloatProperty(default=0.01, min=0.001, max=0.1)
    movement_deadzone: bpy.props.IntProperty(default=2, min=0, max=10)
    
    def modal(self, context, event):
        # Get current brush color
        try:
            current_color = context.scene.tool_settings.unified_paint_settings.color
        except:
            # Fallback if unified paint settings not available
            return {'CANCELLED'}
        
        # Convert RGB to HSV
        h, s, v = colorsys.rgb_to_hsv(current_color[0], current_color[1], current_color[2])
        
        # Get preferences for sensitivity and deadzone
        prefs = context.preferences.addons.get(__package__, None)
        if prefs:
            self.value_sensitivity = prefs.preferences.value_sensitivity
            self.saturation_sensitivity = prefs.preferences.saturation_sensitivity
            self.movement_deadzone = prefs.preferences.movement_deadzone
        
        # Handle mouse movement
        if event.type == 'MOUSEMOVE':
            # Calculate mouse movement delta
            delta_x = event.mouse_x - self.last_mouse_x
            delta_y = event.mouse_y - self.last_mouse_y
            
            # Store current mouse position for display
            self.cur = (event.mouse_x, event.mouse_y)
            
            # Only change saturation if horizontal movement is significant
            if abs(delta_x) > self.movement_deadzone:
                # Left/right: saturation
                sat_delta = delta_x * self.saturation_sensitivity
                s = max(0.0, min(1.0, s + sat_delta))
                self.color_changed = True
            
            # Only change value if vertical movement is significant
            if abs(delta_y) > self.movement_deadzone:
                # Up/down: value
                val_delta = delta_y * self.value_sensitivity  # Positive: up increases value, down decreases value
                v = max(0.0, min(1.0, v + val_delta))
                self.color_changed = True
            
            # Store current values for display
            self.current_value = v
            self.current_sat = s
            self.current_val = v
            
            # Update brush color if changed
            if self.color_changed:
                # Convert HSV back to RGB
                new_r, new_g, new_b = colorsys.hsv_to_rgb(h, s, v)
                context.scene.tool_settings.unified_paint_settings.color = (new_r, new_g, new_b)
                self.color_changed = False
            
            # Update last mouse position
            self.last_mouse_x = event.mouse_x
            self.last_mouse_y = event.mouse_y
            
            # Redraw to show value display
            context.area.tag_redraw()
        
        # Handle mouse button release
        elif event.type == 'RIGHTMOUSE' and event.value == 'RELEASE':
            # Remove draw handler
            if hasattr(self, '_handle'):
                context.space_data.draw_handler_remove(self._handle, 'WINDOW')
                del self._handle
            return {'FINISHED'}
        
        # Handle escape key
        elif event.type == 'ESC':
            # Remove draw handler
            if hasattr(self, '_handle'):
                context.space_data.draw_handler_remove(self._handle, 'WINDOW')
                del self._handle
            return {'CANCELLED'}
        
        return {'RUNNING_MODAL'}
    
    def invoke(self, context, event):
        # Initialize mouse position
        self.mouse_x = event.mouse_x
        self.mouse_y = event.mouse_y
        self.last_mouse_x = event.mouse_x
        self.last_mouse_y = event.mouse_y
        self.color_changed = False
        
        # Initialize display properties
        self.cur = (event.mouse_x, event.mouse_y)
        self.show_display = True
        
        # Get current color values for display
        try:
            current_color = context.scene.tool_settings.unified_paint_settings.color
            h, s, v = colorsys.rgb_to_hsv(current_color[0], current_color[1], current_color[2])
            self.current_value = v
            self.current_sat = s
            self.current_val = v
        except:
            self.current_value = 0.0
            self.current_sat = 0.0
            self.current_val = 0.0
        
        # Explicitly mark display kind
        self.display_kind = 'value_sat'

        # Add draw handler for value display
        self._handle = context.space_data.draw_handler_add(draw_value_display, (self, context), 'WINDOW', 'POST_PIXEL')
        
        # Start modal operation
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

class BRUSHCOLOR_OT_adjust_value(Operator):
    """Adjust brush color value"""
    bl_idname = "brushcolor.adjust_value"
    bl_label = "Adjust Value"
    bl_description = "Adjust brush color value (brightness)"
    
    direction: bpy.props.IntProperty(
        name="Direction",
        description="Direction of adjustment (1 for increase, -1 for decrease)",
        default=1,
        min=-1,
        max=1
    )
    
    def execute(self, context):
        try:
            current_color = context.scene.tool_settings.unified_paint_settings.color
            h, s, v = colorsys.rgb_to_hsv(current_color[0], current_color[1], current_color[2])
            
            # Get sensitivity from preferences
            prefs = context.preferences.addons.get(__package__, None)
            if prefs:
                value_sens = prefs.preferences.value_sensitivity
            else:
                value_sens = 0.01
            
            # Adjust value
            v = max(0.0, min(1.0, v + (self.direction * value_sens)))
            
            # Convert back to RGB
            new_r, new_g, new_b = colorsys.hsv_to_rgb(h, s, v)
            context.scene.tool_settings.unified_paint_settings.color = (new_r, new_g, new_b)
            
        except Exception as e:
            self.report({'ERROR'}, f"Failed to adjust value: {str(e)}")
            return {'CANCELLED'}
        
        return {'FINISHED'}

class BRUSHCOLOR_OT_adjust_saturation(Operator):
    """Adjust brush color saturation"""
    bl_idname = "brushcolor.adjust_saturation"
    bl_label = "Adjust Saturation"
    bl_description = "Adjust brush color saturation"
    
    direction: bpy.props.IntProperty(
        name="Direction",
        description="Direction of adjustment (1 for increase, -1 for decrease)",
        default=1,
        min=-1,
        max=1
    )
    
    def execute(self, context):
        try:
            current_color = context.scene.tool_settings.unified_paint_settings.color
            h, s, v = colorsys.rgb_to_hsv(current_color[0], current_color[1], current_color[2])
            
            # Get sensitivity from preferences
            prefs = context.preferences.addons.get(__package__, None)
            if prefs:
                sat_sens = prefs.preferences.saturation_sensitivity
            else:
                sat_sens = 0.01
            
            # Adjust saturation
            s = max(0.0, min(1.0, s + (self.direction * sat_sens)))
            
            # Convert back to RGB
            new_r, new_g, new_b = colorsys.hsv_to_rgb(h, s, v)
            context.scene.tool_settings.unified_paint_settings.color = (new_r, new_g, new_b)
            
        except Exception as e:
            self.report({'ERROR'}, f"Failed to adjust saturation: {str(e)}")
            return {'CANCELLED'}
        
        return {'FINISHED'}

class BRUSHCOLOR_OT_adjust_hue_button(Operator):
    """Adjust brush color hue with button"""
    bl_idname = "brushcolor.adjust_hue_button"
    bl_label = "Adjust Hue Button"
    bl_description = "Adjust brush color hue with button click"
    
    direction: bpy.props.IntProperty(
        name="Direction",
        description="Direction of adjustment (1 for increase, -1 for decrease)",
        default=1,
        min=-1,
        max=1
    )
    
    def execute(self, context):
        try:
            current_color = context.scene.tool_settings.unified_paint_settings.color
            h, s, v = colorsys.rgb_to_hsv(current_color[0], current_color[1], current_color[2])
            
            # Get sensitivity from preferences
            prefs = context.preferences.addons.get(__package__, None)
            if prefs:
                hue_sens = prefs.preferences.hue_sensitivity
            else:
                hue_sens = 0.01
            
            # Adjust hue
            h = (h + (self.direction * hue_sens)) % 1.0
            
            # Convert back to RGB
            new_r, new_g, new_b = colorsys.hsv_to_rgb(h, s, v)
            context.scene.tool_settings.unified_paint_settings.color = (new_r, new_g, new_b)
            
        except Exception as e:
            self.report({'ERROR'}, f"Failed to adjust hue: {str(e)}")
            return {'CANCELLED'}
        
        return {'FINISHED'}

def add_default_keymaps():
    """Add default keymaps (Ctrl+RMB for value/saturation, Alt+RMB for hue)"""
    cfg = bpy.context.window_manager.keyconfigs.addon
    
    # Create keymaps if they don't exist
    if not cfg.keymaps.__contains__('Sculpt'):
        cfg.keymaps.new('Sculpt', space_type='EMPTY', region_type='WINDOW')
    if not cfg.keymaps.__contains__('Vertex Paint'):
        cfg.keymaps.new('Vertex Paint', space_type='EMPTY', region_type='WINDOW')
    if not cfg.keymaps.__contains__('Weight Paint'):
        cfg.keymaps.new('Weight Paint', space_type='EMPTY', region_type='WINDOW')
    if not cfg.keymaps.__contains__('Image Paint'):
        cfg.keymaps.new('Image Paint', space_type='EMPTY', region_type='WINDOW')
    
    # Add default keymap items for different paint modes
    for km_name in ['Sculpt', 'Vertex Paint', 'Weight Paint', 'Image Paint']:
        if cfg.keymaps.__contains__(km_name):
            kmi = cfg.keymaps[km_name].keymap_items
            # Ctrl+RMB for saturation and value
            kmi.new('brushcolor.adjust_value_saturation', 'RIGHTMOUSE', 'PRESS', ctrl=True)
            # Alt+RMB for hue
            kmi.new('brushcolor.adjust_hue', 'RIGHTMOUSE', 'PRESS', alt=True)

def add_keymaps():
    """Add keymaps based on current preferences"""
    cfg = bpy.context.window_manager.keyconfigs.addon
    
    # Get preferences
    prefs = bpy.context.preferences.addons.get('brush_color_controller', None)
    if not prefs:
        print("No preferences found, using default keymaps")
        # Use default keymaps if preferences not available
        add_default_keymaps()
        return
    
    # Debug info removed for clean console
    
    # Create keymaps if they don't exist
    if not cfg.keymaps.__contains__('Sculpt'):
        cfg.keymaps.new('Sculpt', space_type='EMPTY', region_type='WINDOW')
    if not cfg.keymaps.__contains__('Vertex Paint'):
        cfg.keymaps.new('Vertex Paint', space_type='EMPTY', region_type='WINDOW')
    if not cfg.keymaps.__contains__('Weight Paint'):
        cfg.keymaps.new('Weight Paint', space_type='EMPTY', region_type='WINDOW')
    if not cfg.keymaps.__contains__('Image Paint'):
        cfg.keymaps.new('Image Paint', space_type='EMPTY', region_type='WINDOW')
    
    # Add keymap items for different paint modes
    for km_name in ['Sculpt', 'Vertex Paint', 'Weight Paint', 'Image Paint']:
        if cfg.keymaps.__contains__(km_name):
            kmi = cfg.keymaps[km_name].keymap_items
            
            # Value/Saturation hotkey
            value_sat_key = prefs.preferences.value_sat_key
            value_sat_ctrl = prefs.preferences.value_sat_ctrl
            value_sat_alt = prefs.preferences.value_sat_alt
            value_sat_shift = prefs.preferences.value_sat_shift
            
            # Hue hotkey
            hue_key = prefs.preferences.hue_key
            hue_ctrl = prefs.preferences.hue_ctrl
            hue_alt = prefs.preferences.hue_alt
            hue_shift = prefs.preferences.hue_shift
            
            # Add keymap items - now using separate operators
            kmi.new('brushcolor.adjust_value_saturation', value_sat_key, 'PRESS', 
                   ctrl=value_sat_ctrl, alt=value_sat_alt, shift=value_sat_shift)
            kmi.new('brushcolor.adjust_hue', hue_key, 'PRESS', 
                   ctrl=hue_ctrl, alt=hue_alt, shift=hue_shift)
            
            # Debug info removed for clean console
    
    # Force refresh of keymaps
    bpy.context.window_manager.keyconfigs.update()

def remove_keymaps():
    """Remove existing keymaps"""
    cfg = bpy.context.window_manager.keyconfigs.addon
    
    for km_name in ['Sculpt', 'Vertex Paint', 'Weight Paint', 'Image Paint']:
        if cfg.keymaps.__contains__(km_name):
            kmi = cfg.keymaps[km_name].keymap_items
            # Remove keymap items for our operators
            for kmi_item in kmi[:]:  # Create a copy to iterate
                if kmi_item.idname in ['brushcolor.adjust_hue', 'brushcolor.adjust_value_saturation']:
                    kmi.remove(kmi_item)

def register():
    bpy.utils.register_class(BRUSHCOLOR_OT_adjust_hue)
    bpy.utils.register_class(BRUSHCOLOR_OT_adjust_value_saturation)
    bpy.utils.register_class(BRUSHCOLOR_OT_adjust_value)
    bpy.utils.register_class(BRUSHCOLOR_OT_adjust_saturation)
    bpy.utils.register_class(BRUSHCOLOR_OT_adjust_hue_button)
    
    # Add keymaps
    add_keymaps()

def unregister():
    # Remove keymaps
    remove_keymaps()
    
    bpy.utils.unregister_class(BRUSHCOLOR_OT_adjust_hue_button)
    bpy.utils.unregister_class(BRUSHCOLOR_OT_adjust_saturation)
    bpy.utils.unregister_class(BRUSHCOLOR_OT_adjust_value)
    bpy.utils.unregister_class(BRUSHCOLOR_OT_adjust_value_saturation)
    bpy.utils.unregister_class(BRUSHCOLOR_OT_adjust_hue)
