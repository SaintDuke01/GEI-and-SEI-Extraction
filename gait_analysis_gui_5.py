import time
import cv2
import mediapipe as mp
import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import os
import math
import threading
import subprocess
from datetime import datetime

# 初始化MediaPipe的姿勢偵測模組
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# 全域變數
cap = None
selected_video_path = None
frame_data = []
name=None

def save_data(folder_path, data):
    folder_name = os.path.join(folder_path, "pose_data")
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
    file_name = os.path.join(folder_name, "pose_data.csv")
    df = pd.DataFrame(data, columns=["Frame", "Left_Hip_X", "Left_Hip_Y", "Right_Hip_X", "Right_Hip_Y"])
    df.to_csv(file_name, index=False)
    messagebox.showinfo("資料已儲存", f"資料已儲存到 {file_name}")

def select_video():

    #window.update()
    
    global selected_video_path, cap
    selected_video_path = filedialog.askopenfilename(
        title="選擇影片檔案", 
        filetypes=[("Video Files", "*.mp4;*.avi")]
    )
        
    # 創建全域變數 name

    def submit_name():
        global name  # 使用全域變數來保存姓名
        name = name_entry.get()  # 取得輸入的姓名
        if name:
            print(f"取得的姓名是: {name}")  # 在控制台印出姓名
            window.quit()  # 停止主迴圈，但不立即關閉視窗
        else:
            messagebox.showwarning("姓名輸入", "請輸入姓名！")

    # 創建主視窗
    window = tk.Tk()
    window.title("姓名輸入")

    # 標籤
    name_label = tk.Label(window, text="請輸入英文姓名:")
    name_label.pack()

    # 輸入框
    name_entry = tk.Entry(window)
    name_entry.pack()

    # 按鈕
    submit_button = tk.Button(window, text="提交", command=submit_name)
    submit_button.pack()

    # 啟動主迴圈，直到按下提交
    window.mainloop()

    # 在主迴圈結束後，返回姓名
    window.destroy()  # 關閉視窗

    print(f"最終取得的姓名是: {name}")

    # 初始化主視窗
    window_2 = tk.Tk()
    window_2.withdraw()  # 隱藏主視窗

    # 彈出對話框讓用戶選擇儲存資料夾的位置
    folder_selected = filedialog.askdirectory(title="選擇儲存資料夾的位置")

    # 檢查用戶是否選擇了資料夾
    if folder_selected:
        # 使用當前日期和時間來命名資料夾
        now = datetime.now()
        formatted_date = now.strftime("%Y-%m-%d_%H-%M-%S")
        folder_name_1 = os.path.join(folder_selected, f"joint_data_{formatted_date}_{name}")
        folder_name=folder_name_1
        # 檢查資料夾是否存在，若不存在則建立
        if not os.path.exists(folder_name):
            os.makedirs(folder_name)
        print(f"資料夾已建立: {folder_name}")
    else:
        print("未選擇任何資料夾")


    gei_label.config(text="Analysing")
    sei_label.config(text="Analysing")
    joint_angle_label.config(text="Analysing")

    if selected_video_path:
        video_label.config(text=f"選擇的影片: {os.path.basename(selected_video_path)}")
        cap = cv2.VideoCapture(selected_video_path)

        process_video()

        messagebox.showinfo("gait analysing...","資料分析中，請稍候。")
        
    
    subprocess.run(['python', 'skeleton_video_skeloton_background_processing_4.py', selected_video_path, name,folder_name])
    
# 使用範例
    messagebox.showinfo("finished","資料分析結束。")

    SEI_folders = find_folders_with_keyword(folder_name, "SEI")
    SEI_URL=get_url_of_photo(SEI_folders[0])
    GEI_folders = find_folders_with_keyword(folder_name, "GEI")
    GEI_URL=get_url_of_photo(GEI_folders[0])
    joint_angle_url= find_images_with_keyword(folder_name,"all_angle")
    
    update_gei(GEI_URL[0])         # 替換為實際的 GEI 圖片路徑
    update_sei(SEI_URL[0])         # 替換為實際的 SEI 圖片路徑
    update_joint_angle(joint_angle_url[0])





def find_images_with_keyword(folder_path, keyword):
    matching_images = []
    # 遍歷資料夾中的所有檔案
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            # 檢查檔名中是否包含關鍵字
            if keyword in file:
                matching_images.append(os.path.join(root, file))
    return matching_images

def get_url_of_photo(folder_path):
      # 指定 SEI 資料夾的路徑
    keyword = 'gait_cycle_energy_image'
    images = find_images_with_keyword(folder_path, keyword)

    return images
import os

def find_folders_with_keyword(parent_folder, keyword):
    matching_folders = []
    # 遍歷父資料夾中的所有檔案及資料夾
    for root, dirs, files in os.walk(parent_folder):
        for dir_name in dirs:
            # 檢查資料夾名稱中是否包含關鍵字
            if keyword in dir_name:
                matching_folders.append(os.path.join(root, dir_name))
    return matching_folders


    
def open_camera():
    global cap
    cap = cv2.VideoCapture(0)
    video_label.config(text="使用攝影機作為影片來源")
    process_video()

#--------------------------------------


#--------------------------------------


def process_video():
    
    def calculate_angle(b, a, c):
        a=np.array(a)
        b=np.array(b)
        c=np.array(c)
        radians=math.acos(np.clip(np.dot(b-a, c-a) / (np.linalg.norm(b-a) * np.linalg.norm(c-a)), -1.0, 1.0))
        angle = math.degrees(radians)
        return angle

    global cap, frame_data
    # 储存關節位置的列表
    left_hip_x_list = []
    left_hip_y_list = []
    left_hip_angle_list = []
    right_hip_x_list = []
    right_hip_y_list = []
    right_hip_angle_list = []
    left_knee_x_list = []
    left_knee_y_list = []
    left_knee_angle_list = []
    right_knee_x_list = []
    right_knee_y_list = []
    right_knee_angle_list = []
    left_ankle_x_list = []
    left_ankle_y_list = []
    left_ankle_angle_list = []
    right_ankle_x_list = []
    right_ankle_y_list = []
    right_ankle_angle_list = []
    frame_list=[]

    if not cap.isOpened():
        return
    frame_count=0

    
    with mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.resize(frame, (640, 480))
            img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(img)

            # 畫出偵測的關節點
            if results.pose_landmarks:
                # 获取髋关节、膝关节和踝关节的位置
                left_hip = results.pose_landmarks.landmark[mp_pose.PoseLandmark.LEFT_HIP]
                right_hip = results.pose_landmarks.landmark[mp_pose.PoseLandmark.RIGHT_HIP]
                left_knee = results.pose_landmarks.landmark[mp_pose.PoseLandmark.LEFT_KNEE]
                right_knee = results.pose_landmarks.landmark[mp_pose.PoseLandmark.RIGHT_KNEE]
                left_ankle = results.pose_landmarks.landmark[mp_pose.PoseLandmark.LEFT_ANKLE]
                right_ankle = results.pose_landmarks.landmark[mp_pose.PoseLandmark.RIGHT_ANKLE]
            
                # 将髋关节、膝关节和踝关节的位置添加到列表中
                left_hip_x_list.append(left_hip.x)
                left_hip_y_list.append(left_hip.y)
                right_hip_x_list.append(right_hip.x)
                right_hip_y_list.append(right_hip.y)
                left_knee_x_list.append(left_knee.x)
                left_knee_y_list.append(left_knee.y)
                right_knee_x_list.append(right_knee.x)
                right_knee_y_list.append(right_knee.y)
                left_ankle_x_list.append(left_ankle.x)
                left_ankle_y_list.append(left_ankle.y)
                right_ankle_x_list.append(right_ankle.x)
                right_ankle_y_list.append(right_ankle.y)
                landmarks = results.pose_landmarks.landmark

                # 关节坐标
                left_shoulder = [landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, 
                                 landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]
                left_hip = [landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x, 
                            landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y]
                left_knee = [landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x, 
                             landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y]
                left_ankle = [landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].x, 
                              landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].y]

                left_heel = [landmarks[mp_pose.PoseLandmark.LEFT_HEEL.value].x, 
                             landmarks[mp_pose.PoseLandmark.LEFT_HEEL.value].y]
                left_foot_index = [landmarks[mp_pose.PoseLandmark.LEFT_FOOT_INDEX.value].x, 
                                   landmarks[mp_pose.PoseLandmark.LEFT_FOOT_INDEX.value].y]

                right_shoulder = [landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x, 
                                  landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y]
                right_hip = [landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value].x, 
                             landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value].y]
                right_knee = [landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value].x, 
                              landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value].y]
                right_ankle = [landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value].x, 
                               landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value].y]

                right_heel = [landmarks[mp_pose.PoseLandmark.RIGHT_HEEL.value].x, 
                              landmarks[mp_pose.PoseLandmark.RIGHT_HEEL.value].y]
                right_foot_index = [landmarks[mp_pose.PoseLandmark.RIGHT_FOOT_INDEX.value].x, 
                                    landmarks[mp_pose.PoseLandmark.RIGHT_FOOT_INDEX.value].y]

                left_hip_flexion =  180 - calculate_angle(left_shoulder, left_hip, left_knee)
                right_hip_flexion =  180 - calculate_angle(right_shoulder, right_hip, right_knee)
                left_knee_flexion =  180 - calculate_angle(left_hip, left_knee, left_ankle)
                right_knee_flexion =  180 - calculate_angle(right_hip, right_knee, right_ankle)
                left_knee_ankle_vector = np.array([left_ankle[0] - left_knee[0], left_ankle[1] - left_knee[1]])
                left_heel_foot_index_vector = np.array([left_foot_index[0] - left_heel[0], left_foot_index[1] - left_heel[1]])
                left_ankle_dorsiflexion = np.arccos(np.dot(left_knee_ankle_vector, left_heel_foot_index_vector) / (np.linalg.norm(left_knee_ankle_vector) * np.linalg.norm(left_heel_foot_index_vector))) * 180 / np.pi-90

                # 計算右膝、右踝、右腳跟和右腳趾之間的角度
                right_knee_ankle_vector = np.array([right_ankle[0] - right_knee[0], right_ankle[1] - right_knee[1]])
                right_heel_foot_index_vector = np.array([right_foot_index[0] - right_heel[0], right_foot_index[1] - right_heel[1]])
                right_ankle_dorsiflexion = np.arccos(np.dot(right_knee_ankle_vector, right_heel_foot_index_vector) / (np.linalg.norm(right_knee_ankle_vector) * np.linalg.norm(right_heel_foot_index_vector))) * 180 / np.pi-90

                right_ankle_angle_list.append(right_ankle_dorsiflexion)
                left_ankle_angle_list.append(left_ankle_dorsiflexion)
                right_hip_angle_list.append(right_hip_flexion)
                left_hip_angle_list.append(left_hip_flexion)
                right_knee_angle_list.append(right_knee_flexion)
                left_knee_angle_list.append(left_knee_flexion)
                frame_list.append(frame_count)
                img = cv2.resize(img,(640,480)) 
                mp_drawing.draw_landmarks(
                img,
                results.pose_landmarks,
                mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style())

                cv2.putText(img, str(int(right_ankle_dorsiflexion)) + "deg", 
                    tuple(np.multiply(right_ankle[:2], [640, 480]).astype(int)), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(img, str(int(left_ankle_dorsiflexion)) + "deg", 
                tuple(np.multiply(left_ankle[:2], [640, 480]).astype(int)), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(img, str(int(left_hip_flexion)) + "deg", 
                tuple(np.multiply(left_hip[:2], [640, 480]).astype(int)), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(img, str(int(right_hip_flexion)) + "deg", 
                tuple(np.multiply(right_hip[:2], [640, 480]).astype(int)), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(img, str(int(left_knee_flexion)) + "deg", 
                tuple(np.multiply(left_knee[:2], [640, 480]).astype(int)), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(img, str(int(right_knee_flexion)) + "deg", 
                tuple(np.multiply(right_knee[:2], [640, 480]).astype(int)), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
  


                
                # 儲存姿勢資料
                landmarks = results.pose_landmarks.landmark
                left_hip = [landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x, 
                            landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y]
                right_hip = [landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value].x, 
                             landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value].y]
                frame_data.append([len(frame_data), left_hip[0], left_hip[1], right_hip[0], right_hip[1]])
                frame_count += 1 
            # 更新Tkinter畫面顯示
            #image = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
            image=img
            image = Image.fromarray(image)
            image = ImageTk.PhotoImage(image)
            video_panel.config(image=image)
            video_panel.image = image

            window.update_idletasks()
            window.update()

def save_csv():
    if not frame_data:
        messagebox.showwarning("無資料", "尚未偵測到任何資料")
        return
    folder_path = filedialog.askdirectory(title="選擇儲存資料夾")
    if folder_path:
        save_data(folder_path, frame_data)

def update_gei(image_path):
    # 加載並顯示 GEI 圖片
    image = Image.open(image_path)
    image = image.resize((250, 200), Image.Resampling.LANCZOS)  # 調整圖片大小
    photo = ImageTk.PhotoImage(image)
    gei_label.config(image=photo)
    gei_label.image = photo  # 保存對圖片的引用

def update_sei(image_path):
    # 加載並顯示 SEI 圖片
    image = Image.open(image_path)
    image = image.resize((250, 200), Image.Resampling.LANCZOS)  # 調整圖片大小
    photo = ImageTk.PhotoImage(image)
    sei_label.config(image=photo)
    sei_label.image = photo  # 保存對圖片的引用

def update_joint_angle(image_path):
    # 加載並顯示 Joint Angle 圖片
    image = Image.open(image_path)
    image = image.resize((250, 200), Image.Resampling.LANCZOS)  # 調整圖片大小
    photo = ImageTk.PhotoImage(image)
    joint_angle_label.config(image=photo)
    joint_angle_label.image = photo  # 保存對圖片的引用
def clear_all():
    # 清空所有標籤和區域
    video_label.config(text="尚未選擇影片")
    video_label.pack(fill="x", pady=20)
    video_panel.config(text="video_playing_area", bg="white")
    video_panel.pack(side="left", padx=10, pady=10)
    gei_label.config( text="GEI_displaying_area",bg="lightgray")
    gei_label.pack(pady=5)
    sei_label.config( text="SEI_displaying_area",bg="lightgray")
    sei_label.pack(pady=5)
    joint_angle_label.config( text="Angle_displaying_area",bg="lightgray")
    joint_angle_label.pack(pady=5)


if __name__ == "__main__":
    # 建立主視窗
    window = tk.Tk()
    window.title("Gait Recognition")
    window.geometry("1300x900")

    # 左側按鈕區
    button_frame = tk.Frame(window)
    button_frame.pack(side="left", padx=10, pady=10)

    # 垂直按鈕
    select_button = tk.Button(button_frame, text="選擇影片", command=select_video)
    select_button.pack(fill="x", pady=10)

    camera_button = tk.Button(button_frame, text="開啟攝影機", command=open_camera)
    camera_button.pack(fill="x", pady=10)

    save_button = tk.Button(button_frame, text="儲存資料", command=save_csv)
    save_button.pack(fill="x", pady=10)

    renew_button = tk.Button(button_frame, text="更新頁面", command=clear_all)
    renew_button.pack(fill="x", pady=10)

    video_label = tk.Label(button_frame, text="尚未選擇影片")
    video_label.pack(fill="x", pady=20)

    
    # 右側影片顯示區
    video_frame=tk.Frame(window, width=650, height=500, bg="lightblue")
    video_frame.pack(side="left", padx=10, pady=10)
    video_panel = tk.Label(video_frame)
    video_panel.pack(side="left", padx=10, pady=10)

    # 右側影像顯示區
    image_frame = tk.Frame(window,width=300, height=900)
    image_frame.pack(side="left", padx=10, pady=10)

        # GEI、SEI 和 Joint Angle 的顯示區域
    # 創建一個框架來放置圖片和文字標籤

    # GEI 標籤和圖片顯示
    gei_text_label = tk.Label(image_frame, text="GEI", bg="lightgray")
    gei_text_label.pack(pady=5)
    gei_label = tk.Label(image_frame, bg="lightgray", width=300, height=200)
    gei_label.pack(pady=5)

    # SEI 標籤和圖片顯示
    sei_text_label = tk.Label(image_frame, text="SEI", bg="lightgray")
    sei_text_label.pack(pady=5)
    sei_label = tk.Label(image_frame, bg="lightgray", width=300, height=200)
    sei_label.pack(pady=5)

    # Joint Angle 標籤和圖片顯示
    joint_angle_text_label = tk.Label(image_frame, text="Joint Angle", bg="lightgray")
    joint_angle_text_label.pack(pady=5)
    joint_angle_label = tk.Label(image_frame, bg="lightgray", width=300, height=200)
    joint_angle_label.pack(pady=5)

    # 假設在這裡你會調用相應的函數來更新影像
    # 例如，將圖片的路徑替換為你自己的圖片路徑
  # 替換為實際的 Joint Angle 圖片路徑

    # 啟動GUI
    window.mainloop()