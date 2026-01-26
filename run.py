from app.__init__ import create_app

# 获取主应用实例
app = create_app()

if __name__ == '__main__':

    app.run(debug=True, host="0.0.0.0", port=5000)