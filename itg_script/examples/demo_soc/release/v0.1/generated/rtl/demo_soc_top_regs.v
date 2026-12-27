module demo_soc_top_regs (
  input  wire pclk,
  input  wire presetn,
  input  wire [7:0] paddr,
  input  wire psel,
  input  wire penable,
  input  wire pwrite,
  input  wire [31:0] pwdata,
  input  wire [3:0] pstrb,
  output reg  [31:0] prdata,
  output wire pready,
  output reg  pslverr,
  input  wire [2:0] pprot,
  output reg  err_irq,
  output reg  o_sys_ctrl_en,
  output reg  [1:0] o_sys_ctrl_mode,
  input  wire i_status_busy,
  output reg  o_int_irq,
  output reg  [7:0] o_scratch_val
);

  assign pready = 1'b1;

  localparam integer OFF_SYS_CTRL = 0;
  localparam integer OFF_STATUS = 4;
  localparam integer OFF_INT = 8;
  localparam integer OFF_SCRATCH = 12;

  wire wr_sys_ctrl = psel & penable & pwrite & (paddr == OFF_SYS_CTRL);
  wire rd_sys_ctrl = psel & penable & ~pwrite & (paddr == OFF_SYS_CTRL);
  wire sec_ok_sys_ctrl = 1'b1;
  wire wr_status = psel & penable & pwrite & (paddr == OFF_STATUS);
  wire rd_status = psel & penable & ~pwrite & (paddr == OFF_STATUS);
  wire sec_ok_status = 1'b1;
  wire wr_int = psel & penable & pwrite & (paddr == OFF_INT);
  wire rd_int = psel & penable & ~pwrite & (paddr == OFF_INT);
  wire sec_ok_int = 1'b1;
  wire wr_scratch = psel & penable & pwrite & (paddr == OFF_SCRATCH);
  wire rd_scratch = psel & penable & ~pwrite & (paddr == OFF_SCRATCH);
  wire sec_ok_scratch = 1'b1;

  wire [0:0] wmask_sys_ctrl_en = pstrb[0];
  wire [1:0] wmask_sys_ctrl_mode = {pstrb[0], pstrb[0]};
  wire [0:0] wmask_int_irq = pstrb[0];
  wire [7:0] wmask_scratch_val = {pstrb[0], pstrb[0], pstrb[0], pstrb[0], pstrb[0], pstrb[0], pstrb[0], pstrb[0]};

  always @(posedge pclk or negedge presetn) begin
    if (!presetn) begin
      o_sys_ctrl_en <= 1'd0;
      o_sys_ctrl_mode <= 2'd0;
      o_int_irq <= 1'd0;
      o_scratch_val <= 8'd0;
    end else begin
      if (wr_sys_ctrl & sec_ok_sys_ctrl) begin
        o_sys_ctrl_en <= (o_sys_ctrl_en & ~wmask_sys_ctrl_en) | (pwdata[0:0] & wmask_sys_ctrl_en);
        o_sys_ctrl_mode <= (o_sys_ctrl_mode & ~wmask_sys_ctrl_mode) | (pwdata[2:1] & wmask_sys_ctrl_mode);
      end
      if (wr_int & sec_ok_int) begin
        o_int_irq <= (o_int_irq & ~wmask_int_irq) | ((o_int_irq & ~pwdata[0:0]) & wmask_int_irq);
      end
      if (wr_scratch & sec_ok_scratch) begin
        o_scratch_val <= (o_scratch_val & ~wmask_scratch_val) | (pwdata[7:0] & wmask_scratch_val);
      end
    end
  end

  always @(*) begin
    prdata = {32{1'b0}};
    pslverr = 1'b0;
    case (paddr)
      OFF_SYS_CTRL: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = o_sys_ctrl_en;
          prdata[2:1] = o_sys_ctrl_mode;
        end
      end
      OFF_STATUS: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = i_status_busy;
        end
      end
      OFF_INT: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = o_int_irq;
        end
      end
      OFF_SCRATCH: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[7:0] = o_scratch_val;
        end
      end
      default: begin
        prdata = {32{1'b0}};
      end
    endcase
  end

  wire sec_violation = 1'b0;
  always @(posedge pclk or negedge presetn) begin
    if (!presetn) begin
      err_irq <= 1'b0;
    end else begin
      err_irq <= psel & penable & ~pwrite & sec_violation;
    end
  end

endmodule
