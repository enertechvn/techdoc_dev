"""
User management services and filename parsing - simplified from working system
"""

import secrets
import string
import re
from django.core.mail import send_mail
from django.conf import settings
from django.utils.html import strip_tags


class UserImportService:
    """Simplified service class for user management"""
    
    @staticmethod
    def generate_password(length=12):
        """Generate a secure random password that meets strength requirements"""
        if length < 8:
            length = 8

        # Ensure we have at least one of each required character type
        uppercase = string.ascii_uppercase
        lowercase = string.ascii_lowercase
        digits = string.digits
        special = "!@#$%^&*(),.?\":{}|<>"

        # Start with one character from each required category
        password = [
            secrets.choice(uppercase),
            secrets.choice(lowercase),
            secrets.choice(digits),
            secrets.choice(special)
        ]

        # Fill the rest with random characters from all categories
        all_characters = uppercase + lowercase + digits + special
        for _ in range(length - 4):
            password.append(secrets.choice(all_characters))

        # Shuffle the password to avoid predictable patterns
        secrets.SystemRandom().shuffle(password)

        return ''.join(password)
    
    @staticmethod
    def send_welcome_email(user, password):
        """Send welcome email with login credentials"""
        subject = 'Chào mừng đến với TechDoc - Thông tin đăng nhập'
        
        html_message = f"""
        <html>
        <body>
            <h2>Chào mừng đến với TechDoc - Enertech Vietnam</h2>
            <p>Xin chào <strong>{user.get_full_name() or user.username}</strong>,</p>
            
            <p>Tài khoản TechDoc của bạn đã được tạo thành công. Dưới đây là thông tin đăng nhập:</p>
            
            <div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 15px 0;">
                <p><strong>URL truy cập:</strong> <a href="https://techdoc.enertechvn.com">https://techdoc.enertechvn.com</a></p>
                <p><strong>Tên đăng nhập:</strong> {user.username}</p>
                <p><strong>Mật khẩu tạm thời:</strong> <code style="background-color: #e9ecef; padding: 2px 6px; border-radius: 3px;">{password}</code></p>
            </div>
            
            <p><strong>Lưu ý quan trọng:</strong></p>
            <ul>
                <li>Nên đổi mật khẩu sau lần đăng nhập đầu tiên</li>
                <li>Không chia sẻ thông tin đăng nhập với người khác</li>
                <li>Liên hệ quản trị viên nếu gặp vấn đề đăng nhập</li>
            </ul>
            
            <p>Trân trọng,<br>
            <strong>Đội ngũ TechDoc - Enertech Vietnam</strong></p>
        </body>
        </html>
        """
        
        plain_message = strip_tags(html_message)
        
        try:
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Email send failed: {e}")
            return False
    
    @staticmethod
    def send_password_reset_email(user, reset_token, request):
        """Send password reset email with secure link"""
        subject = 'TechDoc - Yêu cầu thay đổi mật khẩu'
        
        # Get the current site domain
        site_domain = request.get_host()
        reset_link = f"http://{site_domain}/password-reset/{reset_token.token}/"
        
        html_message = f"""
        <html>
        <body>
            <h2>Yêu cầu thay đổi mật khẩu - TechDoc Enertech Vietnam</h2>
            <p>Xin chào <strong>{user.get_full_name() or user.username}</strong>,</p>
            
            <p>Chúng tôi nhận được yêu cầu thay đổi mật khẩu cho tài khoản TechDoc của bạn.</p>
            
            <div style="background-color: #fff3cd; border: 1px solid #ffeaa7; padding: 15px; border-radius: 5px; margin: 15px 0;">
                <p><strong>🔗 Link thay đổi mật khẩu:</strong></p>
                <p><a href="{reset_link}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block;">Thay đổi mật khẩu</a></p>
                <p style="font-size: 12px; color: #856404; margin-top: 10px;">
                    Link này sẽ hết hạn sau 24 giờ và chỉ sử dụng được một lần.
                </p>
            </div>
            
            <p><strong>Lưu ý quan trọng:</strong></p>
            <ul>
                <li>Nếu bạn không yêu cầu thay đổi mật khẩu, vui lòng bỏ qua email này</li>
                <li>Không chia sẻ link này với bất kỳ ai</li>
                <li>Link sẽ tự động vô hiệu sau khi sử dụng</li>
                <li>Liên hệ quản trị viên nếu bạn nghi ngờ tài khoản bị xâm nhập</li>
            </ul>
            
            <p>Trân trọng,<br>
            <strong>Đội ngũ TechDoc - Enertech Vietnam</strong></p>
        </body>
        </html>
        """
        
        plain_message = strip_tags(html_message)
        
        try:
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Password reset email send failed: {e}")
            return False
    
    @staticmethod
    def send_password_change_confirmation_email(user, new_password):
        """Send password change confirmation email with new credentials"""
        subject = 'TechDoc - Mật khẩu đã được cập nhật thành công'
        
        html_message = f"""
        <html>
        <body>
            <h2>Mật khẩu đã được cập nhật - TechDoc Enertech Vietnam</h2>
            <p>Xin chào <strong>{user.get_full_name() or user.username}</strong>,</p>
            
            <p>Mật khẩu tài khoản TechDoc của bạn đã được cập nhật thành công. Dưới đây là thông tin đăng nhập mới:</p>
            
            <div style="background-color: #d4edda; border: 1px solid #c3e6cb; padding: 15px; border-radius: 5px; margin: 15px 0;">
                <p><strong>✅ Thông tin đăng nhập đã cập nhật:</strong></p>
                <p><strong>URL truy cập:</strong> <a href="https://techdoc.enertechvn.com">https://techdoc.enertechvn.com</a></p>
                <p><strong>Tên đăng nhập:</strong> {user.username}</p>
                <p><strong>Mật khẩu mới:</strong> <code style="background-color: #e9ecef; padding: 2px 6px; border-radius: 3px;">{new_password}</code></p>
            </div>
            
            <p><strong>Lưu ý quan trọng:</strong></p>
            <ul>
                <li>Mật khẩu cũ đã không còn hiệu lực</li>
                <li>Hãy sử dụng mật khẩu mới để đăng nhập</li>
                <li>Nên đổi mật khẩu thành mật khẩu cá nhân sau lần đăng nhập đầu tiên</li>
                <li>Không chia sẻ thông tin đăng nhập với người khác</li>
                <li>Liên hệ quản trị viên nếu gặp vấn đề đăng nhập</li>
            </ul>
            
            <p>Trân trọng,<br>
            <strong>Đội ngũ TechDoc - Enertech Vietnam</strong></p>
        </body>
        </html>
        """
        
        plain_message = strip_tags(html_message)
        
        try:
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Password change confirmation email send failed: {e}")
            return False


class FilenameParsingService:
    """Service for extracting metadata from TechDoc filenames"""
    
    @staticmethod
    def parse_filename(filename):
        """
        Parse filename to extract metadata components.
        Expected format: SERIES_FRAME_POLE_OUTPUT_MOUNTING_EFFICIENCY_TYPE_VERSION.ext
        Example: ESC_80M1-2_0.75kW_B3_IE1_-_Drawing_V.23.01.pdf
        Returns dict with extracted components and their database matches.
        """
        # Remove file extension
        base_name = filename
        if '.' in base_name:
            base_name = '.'.join(base_name.split('.')[:-1])
        
        # Initialize result
        result = {
            'parsed_series': '',
            'parsed_efficiency': '',
            'parsed_output': '',
            'parsed_pole': '',
            'parsed_mounting': '',
            'parsed_frame_size': '',
            'parsed_version': '',
            'series_obj': None,
            'efficiency_obj': None,
            'output_obj': None,
            'pole_obj': None,
            'mounting_obj': None,
            'frame_size_obj': None,
            'document_type_obj': None,
        }
        
        try:
            # Import models here to avoid circular imports
            from .models import Series, Efficiency, Output, Pole, Mounting, FrameSize, DocumentType
            
            # Get all metadata from database
            series_codes = {s.code: s for s in Series.objects.all()}
            efficiency_codes = {e.code: e for e in Efficiency.objects.all()}
            output_codes = {o.code: o for o in Output.objects.all()}
            pole_codes = {p.code: p for p in Pole.objects.all()}
            mounting_codes = {m.code: m for m in Mounting.objects.all()}
            frame_size_codes = {f.code: f for f in FrameSize.objects.all()}
            doc_type_codes = {d.code: d for d in DocumentType.objects.all()}
            
            # Parse series (ESC, ESA, etc.) - should be at the beginning
            for code in series_codes:
                if base_name.upper().startswith(code.upper()):
                    result['parsed_series'] = code
                    result['series_obj'] = series_codes[code]
                    break
            
            # Parse efficiency (IE1, IE2, IE3, IE4, IE5)
            for code in efficiency_codes:
                if re.search(rf'\b{re.escape(code)}\b', base_name, re.IGNORECASE):
                    result['parsed_efficiency'] = code
                    result['efficiency_obj'] = efficiency_codes[code]
                    break
            
            # Parse output (look for kW pattern: 0.75kW, 1.1kW, etc.)
            output_match = re.search(r'(\d+(?:\.\d+)?)kW', base_name, re.IGNORECASE)
            if output_match:
                output_value = output_match.group(1)
                result['parsed_output'] = output_value + 'kW'
                # Match with database output codes
                for code, obj in output_codes.items():
                    if code == output_value:
                        result['output_obj'] = obj
                        break
            
            # Parse pole count (look for -2, -4, -6, -8 patterns)
            pole_match = re.search(r'-(\d+)', base_name)
            if pole_match:
                pole_value = pole_match.group(1)
                result['parsed_pole'] = pole_value
                # Match with database pole codes
                if pole_value in pole_codes:
                    result['pole_obj'] = pole_codes[pole_value]
            
            # Parse mounting (B3, B5, B14, etc.)
            for code in mounting_codes:
                if re.search(rf'\b{re.escape(code)}\b', base_name, re.IGNORECASE):
                    result['parsed_mounting'] = code
                    result['mounting_obj'] = mounting_codes[code]
                    break
            
            # Parse frame size (80M1, 90L, 112M, etc.) - more complex patterns
            for code in frame_size_codes:
                # Look for exact match with word boundaries
                if re.search(rf'\b{re.escape(code)}\b', base_name, re.IGNORECASE):
                    result['parsed_frame_size'] = code
                    result['frame_size_obj'] = frame_size_codes[code]
                    break
            
            # Parse document type (Drawing, Manual, Datasheet, etc.)
            type_patterns = {
                'drawing': ['drawing', 'dwg'],
                'manual': ['manual', 'man'],
                'datasheet': ['datasheet', 'data', 'sheet'],
                'certificate': ['certificate', 'cert'],
                'specification': ['specification', 'spec'],
                'test_report': ['test', 'report'],
                'catalog': ['catalog', 'catalogue']
            }
            
            for doc_type, patterns in type_patterns.items():
                for pattern in patterns:
                    if re.search(rf'\b{re.escape(pattern)}\b', base_name, re.IGNORECASE):
                        if doc_type in doc_type_codes:
                            result['document_type_obj'] = doc_type_codes[doc_type]
                        break
                if result['document_type_obj']:
                    break
            
            # Parse version (V.23.01, V1.2, etc.)
            version_match = re.search(r'V\.?\d+(?:\.\d+)*', base_name, re.IGNORECASE)
            if version_match:
                result['parsed_version'] = version_match.group(0)
            
        except Exception as e:
            print(f"Filename parsing error: {e}")
        
        return result
    
    @staticmethod
    def extract_core_filename(filename):
        """
        Extract core filename by removing version part after document type.
        Version part starts after one space from the document type value.
        E.g. 'ESC_80M1-2_0.75kW_B3_IE1_-_Drawing V.23.01.pdf' -> 'ESC_80M1-2_0.75kW_B3_IE1_-_Drawing'
        """
        # Remove file extension
        base_name = filename
        if '.' in base_name:
            base_name = '.'.join(base_name.split('.')[:-1])
        
        # Look for document type patterns
        type_patterns = ['drawing', 'manual', 'datasheet', 'certificate', 'specification', 'test', 'catalog']
        
        for doc_type in type_patterns:
            # Find document type in filename (case insensitive)
            pattern = rf'\b{re.escape(doc_type)}\b'
            match = re.search(pattern, base_name, re.IGNORECASE)
            if match:
                # Get position after document type
                end_pos = match.end()
                # Look for space after document type - version starts after first space
                remaining_part = base_name[end_pos:]
                space_pos = remaining_part.find(' ')
                if space_pos != -1:
                    # Version found, return core filename without version
                    return base_name[:end_pos + space_pos].strip()
        
        # No version pattern found, return full base name
        return base_name.strip()
    
    @staticmethod
    def validate_filename_metadata(filename):
        """
        Validate filename by checking if all extracted metadata codes are valid.
        Returns error message if invalid, None if valid.
        """
        try:
            # Import models here to avoid circular imports
            from .models import Series, Efficiency, Output, Pole, Mounting, FrameSize, DocumentType
            
            # Remove file extension
            base_name = filename
            if '.' in base_name:
                base_name = '.'.join(base_name.split('.')[:-1])
            
            # Get all valid codes from database
            valid_series = [s.code.upper() for s in Series.objects.all()]
            valid_efficiency = [e.code.upper() for e in Efficiency.objects.all()]
            valid_output = [o.code for o in Output.objects.all()]
            valid_pole = [p.code for p in Pole.objects.all()]
            valid_mounting = [m.code.upper() for m in Mounting.objects.all()]
            valid_frame_size = [f.code.upper() for f in FrameSize.objects.all()]
            
            # Check for potentially invalid mounting codes (common mistake patterns)
            mounting_pattern = r'\b([A-Z]\d+)\b'
            mounting_matches = re.findall(mounting_pattern, base_name)
            for match in mounting_matches:
                if match.upper() not in valid_mounting:
                    # Check if it looks like a mounting code but is invalid
                    if re.match(r'^[A-Z]\d+$', match):
                        return f"Invalid filename format: Unknown mounting code: '{match}'. Valid codes: {', '.join(sorted(valid_mounting))}"
            
            # Check for invalid efficiency codes
            efficiency_pattern = r'\b(IE\d+)\b'
            efficiency_matches = re.findall(efficiency_pattern, base_name, re.IGNORECASE)
            for match in efficiency_matches:
                if match.upper() not in valid_efficiency:
                    return f"Invalid filename format: Unknown efficiency code: '{match}'. Valid codes: {', '.join(sorted(valid_efficiency))}"
            
            # Check for invalid series codes (at beginning of filename)
            for series in ['ESC', 'ESA', 'ESS', 'ESD', 'ESI', 'YB3']:  # Common series that might be misspelled
                if base_name.upper().startswith(series):
                    if series not in valid_series:
                        return f"Invalid filename format: Unknown series code: '{series}'. Valid codes: {', '.join(sorted(valid_series))}"
                    break
            
            # Check for invalid pole patterns
            pole_pattern = r'-(\d+)'
            pole_matches = re.findall(pole_pattern, base_name)
            for match in pole_matches:
                if match not in valid_pole:
                    return f"Invalid filename format: Unknown pole count: '{match}'. Valid codes: {', '.join(sorted(valid_pole))}"
            
            # Check for invalid frame size patterns (more complex validation)
            frame_pattern = r'\b(\d+[A-Z]+\d*)\b'
            frame_matches = re.findall(frame_pattern, base_name)
            for match in frame_matches:
                if match.upper() not in valid_frame_size:
                    # Only flag if it looks like a frame size pattern
                    if re.match(r'^\d+[A-Z]+\d*$', match):
                        return f"Invalid filename format: Unknown frame size: '{match}'. Check valid frame sizes"
            
            return None  # All validations passed
            
        except Exception as e:
            print(f"Filename validation error: {e}")
            return None
    
    @staticmethod
    def validate_filename_completeness(filename):
        """
        Validate that filename contains all required Enertech specification components.
        Required: series, frame, pole, output, mounting, efficiency, document_type (7 total)
        Returns error message if incomplete, None if complete.
        """
        try:
            # Parse filename to check what components are found
            parsed_data = FilenameParsingService.parse_filename(filename)
            
            required_components = [
                ('series', parsed_data['series_obj'], 'Series'),
                ('frame', parsed_data['frame_size_obj'], 'Frame Size'), 
                ('pole', parsed_data['pole_obj'], 'Pole Count'),
                ('output', parsed_data['output_obj'], 'Output Power'),
                ('mounting', parsed_data['mounting_obj'], 'Mounting Type'),
                ('efficiency', parsed_data['efficiency_obj'], 'Efficiency Class'),
                ('document_type', parsed_data['document_type_obj'], 'Document Type')
            ]
            
            found_components = []
            missing_components = []
            
            for component_key, component_obj, component_name in required_components:
                if component_obj:
                    found_components.append(component_name.lower())
                else:
                    missing_components.append(component_name.lower())
            
            found_count = len(found_components)
            total_required = len(required_components)
            
            if found_count < total_required:
                component_list = ', '.join([comp.replace('_', ' ') for comp, _, _ in required_components])
                return f"Incomplete Enertech specification (found {found_count}, need {total_required}: {component_list})"
            
            return None  # Complete filename
            
        except Exception as e:
            print(f"Filename completeness validation error: {e}")
            return None
    
    @staticmethod
    def recompose_filename(series_obj, frame_size_obj, pole_obj, output_obj, mounting_obj, efficiency_obj, document_type_obj, original_filename=None):
        """
        Recompose filename from metadata objects following convention:
        SERIES_FRAME-POLE_OUTPUT_MOUNTING_EFFICIENCY_-_TYPE_VERSION.ext
        Example: ESC 80M1-2 0.75kW B3 IE1 - Drawing V.23.01.pdf
        
        Args:
            All 7 metadata objects (required)
            original_filename: Used to extract version and extension
            
        Returns:
            Recomposed filename string
        """
        try:
            # Extract version and extension from original filename if provided
            version = ""
            extension = ".pdf"  # Default extension
            
            if original_filename:
                # Extract extension
                if '.' in original_filename:
                    extension = '.' + original_filename.split('.')[-1]
                
                # Parse original to get version
                parsed_data = FilenameParsingService.parse_filename(original_filename)
                if parsed_data['parsed_version']:
                    version = f" {parsed_data['parsed_version']}"
            
            # Build filename components
            series_part = series_obj.code if series_obj else ""
            frame_part = frame_size_obj.code if frame_size_obj else ""
            pole_part = f"-{pole_obj.code}" if pole_obj else ""
            output_part = f"{output_obj.code}kW" if output_obj else ""
            mounting_part = f"{mounting_obj.code}" if mounting_obj else ""
            efficiency_part = f"{efficiency_obj.code}" if efficiency_obj else ""
            type_part = f"- {document_type_obj.label}" if document_type_obj else ""
            
            # Compose the filename following the pattern with proper spacing
            filename = f"{series_part} {frame_part}{pole_part} {output_part} {mounting_part} {efficiency_part} {type_part}{version}{extension}"
            
            return filename
            
        except Exception as e:
            print(f"Filename recomposition error: {e}")
            return None